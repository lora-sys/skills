import assert from "node:assert/strict";
import { test } from "node:test";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { mkdtempSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { run, readKeychainToken } from "../upload.mjs";

function tempDir(t) {
  const dir = mkdtempSync(join(tmpdir(), "fu-test-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  return dir;
}

function tempFile(t, name, content) {
  const file = join(tempDir(t), name);
  writeFileSync(file, content);
  return file;
}

function stubFetch(handler) {
  globalThis.__origFetch ??= globalThis.fetch;
  globalThis.fetch = handler;
  return () => {
    globalThis.fetch = globalThis.__origFetch;
  };
}

test("run(): presign -> PUT -> public URL end to end", async (t) => {
  const file = tempFile(t, "shot.png", Buffer.from("12345678"));
  process.env.UPLOAD_SIGNER_URL = "https://signer.example.com/";
  process.env.UPLOAD_TOKEN = "test-token";

  const calls = [];
  const restore = stubFetch(async (url, opts) => {
    calls.push({ url: String(url), opts });
    if (String(url).endsWith("/presign")) {
      const body = JSON.parse(opts.body);
      assert.equal(body.filename, "shot.png");
      assert.equal(body.size, 8);
      assert.equal(body.retention, "temp");
      assert.equal(body.contentType, "image/png");
      assert.equal(opts.headers.authorization, "Bearer test-token");
      return new Response(
        JSON.stringify({
          ok: true,
          key: "temp/shot-abc.png",
          uploadUrl: "https://r2.example.com/put",
          publicUrl: "https://assets.example.com/temp/shot-abc.png",
          headers: { "Content-Type": "image/png" },
          retention: "temp",
        }),
        { status: 200, headers: { "content-type": "application/json" } },
      );
    }
    if (String(url) === "https://r2.example.com/put") {
      assert.equal(opts.method, "PUT");
      assert.equal(opts.headers["Content-Type"], "image/png");
      assert.equal(opts.body.length, 8);
      return new Response("", { status: 200 });
    }
    if (String(url) === "https://assets.example.com/temp/shot-abc.png") {
      assert.equal(opts.method, "HEAD");
      return new Response("data", { status: 200 });
    }
    throw new Error(`unexpected fetch: ${url}`);
  });

  let out;
  try {
    out = await run([file, "--retention", "temp"]);
  } finally {
    restore();
  }

  assert.equal(out.ok, true);
  assert.equal(out.retention, "temp");
  assert.equal(out.size, 8);
  assert.equal(out.url, "https://assets.example.com/temp/shot-abc.png");
  assert.equal(out.verified, true);
  assert.equal(calls.length, 3, "expect presign, PUT, and public URL HEAD");
});

test("run(): rejects unsupported files before any network call", async (t) => {
  const file = tempFile(t, "evil.exe", Buffer.from("x"));
  let called = false;
  const restore = stubFetch(async () => {
    called = true;
    throw new Error("should not be called");
  });
  try {
    await assert.rejects(run([file]), /unsupported file extension/);
    assert.equal(called, false);
  } finally {
    restore();
  }
});

test("run(): falls back to R2_PUBLIC_BASE_URL when signer omits publicUrl", async (t) => {
  const file = tempFile(t, "a.jpg", Buffer.from("1234"));
  process.env.UPLOAD_SIGNER_URL = "https://signer.example.com";
  process.env.UPLOAD_TOKEN = "t";
  process.env.R2_PUBLIC_BASE_URL = "https://fallback.example.com/";
  const restore = stubFetch(async (url) => {
    if (String(url).endsWith("/presign")) {
      return new Response(
        JSON.stringify({ ok: true, key: "temp/2026/a.jpg", uploadUrl: "https://r2.example.com/put" }),
        { status: 200, headers: { "content-type": "application/json" } },
      );
    }
    return new Response("", { status: 200 });
  });
  let out;
  try {
    out = await run([file]);
  } finally {
    restore();
    delete process.env.R2_PUBLIC_BASE_URL;
  }
  assert.equal(out.url, "https://fallback.example.com/temp/2026/a.jpg");
});

test("run(): non-retryable signer error (401) fails fast without PUT", async (t) => {
  const file = tempFile(t, "c.png", Buffer.from("1234"));
  process.env.UPLOAD_SIGNER_URL = "https://signer.example.com";
  process.env.UPLOAD_TOKEN = "bad-token";
  let presigns = 0;
  const restore = stubFetch(async () => {
    presigns++;
    return new Response(JSON.stringify({ error: "unauthorized" }), {
      status: 401,
      headers: { "content-type": "application/json" },
    });
  });
  try {
    await assert.rejects(run([file]), /signer 401: unauthorized/);
    assert.equal(presigns, 1, "must not retry a 401");
  } finally {
    restore();
  }
});

test("readKeychainToken(): returns the stored token with a cold-compile-safe timeout", () => {
  let seen;
  const result = readKeychainToken({
    platform: "darwin",
    exec: (file, args, opts) => {
      seen = { file, args, opts };
      return " stored-token\n";
    },
  });
  assert.deepEqual(result, { ok: true, token: "stored-token" });
  assert.equal(seen.file, "/usr/bin/swift");
  assert.equal(seen.args[0], "-e");
  assert.equal(seen.opts.timeout, 120_000);
});

test("readKeychainToken(): timeout is a read failure, not missing credentials", () => {
  const timeoutError = new Error("spawnSync /usr/bin/swift ETIMEDOUT");
  timeoutError.code = "ETIMEDOUT";
  const result = readKeychainToken({
    platform: "darwin",
    timeoutMs: 120_000,
    exec: () => {
      throw timeoutError;
    },
  });
  assert.equal(result.ok, false);
  assert.equal(result.kind, "failed");
  assert.match(result.message, /timed out after 120s/);
  assert.doesNotMatch(result.message, /missing/i);
});

test("readKeychainToken(): distinguishes missing item from reader failure", () => {
  const notFoundError = new Error("Command failed");
  notFoundError.status = 44;
  assert.deepEqual(
    readKeychainToken({
      platform: "darwin",
      exec: () => {
        throw notFoundError;
      },
    }),
    { ok: false, kind: "not-found" },
  );

  const compileError = new Error("Command failed");
  compileError.status = 1;
  compileError.stderr = "error: unable to load standard library";
  const failed = readKeychainToken({
    platform: "darwin",
    exec: () => {
      throw compileError;
    },
  });
  assert.equal(failed.ok, false);
  assert.equal(failed.kind, "failed");
  assert.match(failed.message, /unable to load standard library/);
});

test("run(): re-signs once on expired (403) PUT", async (t) => {
  const file = tempFile(t, "b.webm", Buffer.from("12345"));
  process.env.UPLOAD_SIGNER_URL = "https://signer.example.com";
  process.env.UPLOAD_TOKEN = "t";
  let presigns = 0;
  let puts = 0;
  const restore = stubFetch(async (url, opts) => {
    if (String(url).endsWith("/presign")) {
      presigns++;
      return new Response(
        JSON.stringify({
          ok: true,
          key: "temp/b-abc.webm",
          uploadUrl: "https://r2.example.com/put",
          publicUrl: "https://assets.example.com/temp/b-abc.webm",
        }),
        { status: 200, headers: { "content-type": "application/json" } },
      );
    }
    if (opts.method === "HEAD") return new Response(null, { status: 200 });
    puts++;
    if (puts === 1) return new Response("expired", { status: 403 });
    return new Response("", { status: 200 });
  });
  let out;
  try {
    out = await run([file]);
  } finally {
    restore();
  }
  assert.equal(presigns, 2, "re-signed after 403");
  assert.equal(puts, 2, "two PUT attempts only; HEAD is not a PUT");
  assert.equal(out.ok, true);
});

test("single-file CLI runs through an installed skill symlink", (t) => {
  const link = join(tempDir(t), "scripts");
  symlinkSync(fileURLToPath(new URL("../", import.meta.url)), link, "junction");
  const result = spawnSync(process.execPath, [join(link, "upload.mjs"), "--help"], { encoding: "utf8" });
  assert.equal(result.status, 0);
  assert.match(result.stdout, /Usage: upload\.mjs/);
});

function batch(args) {
  const script = fileURLToPath(new URL("../upload-many.mjs", import.meta.url));
  const offline = `globalThis.fetch = async () => new Response("slow down", {
    status: 429, headers: { "retry-after": "42" }
  });`;
  return spawnSync(process.execPath, ["--import", `data:text/javascript,${encodeURIComponent(offline)}`, script, ...args], {
    env: { UPLOAD_TOKEN: "test", UPLOAD_RELEASE_TOKEN: "test", UPLOAD_SIGNER_URL: "https://example.invalid" },
    encoding: "utf8",
  });
}

test("permanent storage needs explicit confirmation even with a configured token", async (t) => {
  const file = tempFile(t, "asset.png", "data");
  const args = [file, "--retention", "release"];
  const previous = process.env.UPLOAD_RELEASE_TOKEN;
  try {
    process.env.UPLOAD_RELEASE_TOKEN = "test";
    await assert.rejects(run(args), /--confirm-release/);
    delete process.env.UPLOAD_RELEASE_TOKEN;
    await assert.rejects(run([...args, "--confirm-release"]), /UPLOAD_RELEASE_TOKEN/);
  } finally {
    if (previous === undefined) delete process.env.UPLOAD_RELEASE_TOKEN;
    else process.env.UPLOAD_RELEASE_TOKEN = previous;
  }
  const result = batch([...args, "--force"]);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /--confirm-release/);
});

test("batch continues past an ordinary error but stops on a non-JSON signer 429", (t) => {
  const file = tempFile(t, "limited.png", "data");
  const result = batch([`${file}.missing`, file, file]);
  assert.equal(result.status, 1);
  const [missing, limited, skipped, summary] = result.stdout.trim().split("\n").map(JSON.parse);
  assert.match(missing.error, /file not found/);
  assert.equal(limited.retryAfter, "42");
  assert.equal(skipped.skipped, true);
  assert.deepEqual(summary, { ok: false, summary: true, uploaded: 0, failed: 2, skipped: 1 });
});
