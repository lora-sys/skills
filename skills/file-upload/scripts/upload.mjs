#!/usr/bin/env node
import { existsSync, realpathSync } from "node:fs";
import { readFile, stat } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import { basename } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { validateUploadRequest, mimeFor, RETENTION_VALUES } from "../shared/policy.mjs";

const MAX_ATTEMPTS = 3;
const BASE_BACKOFF_MS = 1000;
const HTTP_TIMEOUT_MS = 30_000;
const KEYCHAIN_READ_TIMEOUT_MS = 120_000;
const KEYCHAIN_NOT_FOUND_EXIT = 44;
const DEFAULT_UPLOAD_SIGNER_URL =
  "https://asset-upload-signer.3526039967.workers.dev";
const KEYCHAIN_SERVICE = "lora-file-upload";
const KEYCHAIN_READ_SCRIPT = String.raw`
import Foundation
import Security
import LocalAuthentication

let context = LAContext()
context.interactionNotAllowed = true
let query: [String: Any] = [
  kSecClass as String: kSecClassGenericPassword,
  kSecAttrService as String: "${KEYCHAIN_SERVICE}",
  kSecAttrAccount as String: NSUserName(),
  kSecMatchLimit as String: kSecMatchLimitOne,
  kSecReturnData as String: true,
  kSecUseAuthenticationContext as String: context,
]
var item: CFTypeRef?
let status = SecItemCopyMatching(query as CFDictionary, &item)
guard status == errSecSuccess else {
  if status == errSecItemNotFound {
    exit(${KEYCHAIN_NOT_FOUND_EXIT})
  }
  FileHandle.standardError.write(Data("SecItemCopyMatching failed with OSStatus \(status)".utf8))
  exit(1)
}
guard let data = item as? Data,
      let token = String(data: data, encoding: .utf8),
      !token.isEmpty else {
  FileHandle.standardError.write(Data("Keychain item has an empty or non-UTF8 token".utf8))
  exit(1)
}
print(token)
`;

let keychainResult;

export function readKeychainToken({
  exec = execFileSync,
  platform = process.platform,
  timeoutMs = KEYCHAIN_READ_TIMEOUT_MS,
} = {}) {
  if (platform !== "darwin") return { ok: false, kind: "not-found" };

  try {
    const token = exec("/usr/bin/swift", ["-e", KEYCHAIN_READ_SCRIPT], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
      timeout: timeoutMs,
    }).trim();
    if (!token) {
      return { ok: false, kind: "failed", message: "swift reader returned an empty token" };
    }
    return { ok: true, token };
  } catch (err) {
    if (err.code === "ETIMEDOUT") {
      return {
        ok: false,
        kind: "failed",
        message: `swift reader timed out after ${Math.round(timeoutMs / 1000)}s`,
      };
    }
    if (err.status === KEYCHAIN_NOT_FOUND_EXIT) {
      return { ok: false, kind: "not-found" };
    }
    const detail = String(err.stderr ?? "").trim() || err.message;
    return { ok: false, kind: "failed", message: `swift reader failed: ${detail}` };
  }
}

function keychainToken() {
  if (!keychainResult?.ok) keychainResult = readKeychainToken();
  return keychainResult;
}

function env(name) {
  let v = process.env[name];
  if (!v && name === "UPLOAD_SIGNER_URL") v = DEFAULT_UPLOAD_SIGNER_URL;
  if (!v && name === "UPLOAD_TOKEN") {
    const result = keychainToken();
    if (result.ok) {
      v = result.token;
    } else if (result.kind === "not-found") {
      const source = process.platform === "darwin" ? ` or macOS Keychain item ${KEYCHAIN_SERVICE}` : "";
      fail(`missing environment variable ${name}${source} (see references/setup.md)`);
    } else {
      fail(`failed to read macOS Keychain item ${KEYCHAIN_SERVICE}: ${result.message} (see references/setup.md)`);
    }
  }
  if (!v) fail(`missing environment variable ${name} (see references/setup.md)`);
  return v;
}

function fail(msg) {
  throw new Error(msg);
}

function usage() {
  return `Usage: upload.mjs <file> [--retention temp|release] [--confirm-release]
Permanent uploads require --confirm-release and UPLOAD_RELEASE_TOKEN.

Uploads one file via a presigned R2 PUT URL and prints a public link.

Env (required): UPLOAD_TOKEN (or macOS Keychain item "lora-file-upload")
Env (optional): UPLOAD_SIGNER_URL (defaults to the lora-sys signer), R2_PUBLIC_BASE_URL
`;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function parseUploadArgs(args, batch = false) {
  const { positionals: files, values } = parseArgs({
    args,
    allowPositionals: true,
    options: {
      retention: { type: "string", default: "temp" },
      "confirm-release": { type: "boolean" },
      ...(batch && { force: { type: "boolean" } }),
    },
  });
  if (!files.length || files.includes("") || (!batch && files.length !== 1)) {
    fail(batch ? "expected one or more files" : "expected one file");
  }
  const { retention, force } = values;
  if (!RETENTION_VALUES.includes(retention)) fail("retention must be temp or release");
  if (retention === "release" && (!values["confirm-release"] || !process.env.UPLOAD_RELEASE_TOKEN)) {
    fail("retention=release needs --confirm-release and UPLOAD_RELEASE_TOKEN; verification media must use temp");
  }
  return { files, force, upload: (file, size) => uploadFile(file, size, retention) };
}

async function requestPresign({ file, size, retention }) {
  const url = env("UPLOAD_SIGNER_URL").replace(/\/$/, "") + "/presign";
  const token = env("UPLOAD_TOKEN");
  const releaseToken = retention === "release" ? env("UPLOAD_RELEASE_TOKEN") : null;
  const body = JSON.stringify({
    filename: basename(file),
    size,
    contentType: mimeFor(file),
    retention,
  });
  let lastErr;
  for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
    try {
      const headers = {
        "content-type": "application/json",
        authorization: `Bearer ${token}`,
      };
      if (retention === "release") {
        headers["x-release-token"] = releaseToken;
      }
      const res = await fetch(url, {
        method: "POST",
        headers,
        body,
        signal: AbortSignal.timeout(HTTP_TIMEOUT_MS),
      });
      if (res.status === 429) {
        const wait = res.headers.get("retry-after") ?? "60";
        const err = new Error(`signer 429: rate limited; wait ${wait}s; do not re-run this command`);
        err.status = 429;
        err.retryAfter = wait;
        throw err;
      }
      const text = await res.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch {
        if (res.ok) throw new Error(`signer returned non-JSON (${res.status})`);
      }
      if (!res.ok) {
        const err = new Error(`signer ${res.status}: ${data?.error ?? text.slice(0, 200)}`);
        err.status = res.status;
        throw err;
      }
      return data;
    } catch (err) {
      lastErr = err;
      if (err.status && err.status < 500) throw err;
      if (attempt < MAX_ATTEMPTS) await sleep(BASE_BACKOFF_MS * 2 ** (attempt - 1));
    }
  }
  throw lastErr;
}

async function putFile(signerResult, bytes) {
  const timeoutMs = Math.max(HTTP_TIMEOUT_MS, Math.ceil((bytes.length / 512_000) * 1000));
  let lastErr;
  for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
    try {
      const res = await fetch(signerResult.uploadUrl, {
        method: "PUT",
        headers: signerResult.headers,
        body: bytes,
        signal: AbortSignal.timeout(timeoutMs),
      });
      if (!res.ok) {
        const err = new Error(`R2 PUT ${res.status}: ${(await res.text()).slice(0, 200)}`);
        err.status = res.status;
        throw err;
      }
      return;
    } catch (err) {
      lastErr = err;
      if (err.status && err.status < 500 && err.status !== 429) throw err;
      if (attempt < MAX_ATTEMPTS) await sleep(BASE_BACKOFF_MS * 2 ** (attempt - 1));
    }
  }
  throw lastErr;
}

async function verifyPublicUrl(publicUrl) {
  for (let attempt = 1; attempt <= 2; attempt++) {
    try {
      // HEAD only checks accessibility; GET would download the whole video.
      const res = await fetch(publicUrl, {
        method: "HEAD",
        signal: AbortSignal.timeout(HTTP_TIMEOUT_MS),
      });
      if (res.ok) return true;
      if (res.status >= 500 && attempt < 2) {
        await sleep(BASE_BACKOFF_MS);
        continue;
      }
      return false;
    } catch {
      if (attempt < 2) {
        await sleep(BASE_BACKOFF_MS);
        continue;
      }
      return false;
    }
  }
  return false;
}

export async function fileSize(file) {
  const info = await stat(file).catch((err) => {
    if (err.code === "ENOENT") fail(`file not found: ${file}`);
    throw err;
  });
  if (!info.isFile()) fail(`not a regular file: ${file}`);
  return info.size;
}

async function uploadFile(file, size, retention) {
  const checked = validateUploadRequest({ filename: basename(file), size, retention });
  if (!checked.ok) fail(checked.error);

  const bytes = await readFile(file);
  if (bytes.length !== size) fail("file size changed after validation; aborting");

  let signerResult = await requestPresign({ file, size, retention });
  try {
    await putFile(signerResult, bytes);
  } catch (err) {
    if (err.status !== 403) throw err;
    signerResult = await requestPresign({ file, size, retention });
    await putFile(signerResult, bytes);
  }

  const publicUrl =
    signerResult.publicUrl ||
    (process.env.R2_PUBLIC_BASE_URL
      ? `${process.env.R2_PUBLIC_BASE_URL.replace(/\/$/, "")}/${signerResult.key}`
      : null);

  if (!publicUrl) {
    fail("upload succeeded but no public URL was returned; set R2_PUBLIC_BASE_URL");
  }

  const verified = await verifyPublicUrl(publicUrl);
  if (!verified) {
    fail("upload succeeded but public URL is not accessible; check domain binding and CORS");
  }

  return {
    ok: true,
    file,
    key: signerResult.key,
    url: publicUrl,
    retention,
    size,
    verified: true,
  };
}

export async function run(argv) {
  const { files: [file], upload } = parseUploadArgs(argv);
  return upload(file, await fileSize(file));
}

if (existsSync(process.argv[1]) && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  if (!args.length || (args.length === 1 && ["--help", "-h"].includes(args[0]))) {
    process.stdout.write(usage());
  } else {
    try {
      console.log(JSON.stringify(await run(args)));
    } catch (err) {
      console.error(`upload: ${err.message}`);
      process.exitCode = 1;
    }
  }
}
