#!/usr/bin/env node
import { fileSize, parseUploadArgs } from "./upload.mjs";

const MAX_FILES = 10;
const MAX_BATCH_BYTES = 1024 ** 3;

async function prepareBatch(files, force) {
  const batch = [];
  let total = 0;
  for (const file of files) {
    try {
      const size = await fileSize(file);
      batch.push({ file, size });
      total += size;
    } catch (error) {
      batch.push({ file, error });
    }
    if (!force && (files.length > MAX_FILES || total > MAX_BATCH_BYTES)) {
      throw new Error(`batch budget exceeded (${MAX_FILES} files / 1 GiB). Split the batch or use --force.`);
    }
  }
  return batch;
}

async function uploadMany(args) {
  const { files, force, upload } = parseUploadArgs(args, true);
  const batch = await prepareBatch(files, force);
  let uploaded = 0, failed = 0, skipped = 0;
  for (const { file, size, error } of batch) {
    if (skipped) {
      console.log(JSON.stringify({ file, ok: false, skipped: true }));
      continue;
    }
    try {
      if (error) throw error;
      const result = await upload(file, size);
      console.log(JSON.stringify(result));
      uploaded++;
    } catch (err) {
      failed++;
      console.error(`upload-many: ${file}: ${err.message}`);
      console.log(JSON.stringify({ file, ok: false, error: err.message, retryAfter: err.retryAfter }));
      if (err.retryAfter != null) skipped = files.length - uploaded - failed;
    }
  }
  console.log(JSON.stringify({ ok: failed === 0, summary: true, uploaded, failed, skipped }));
  if (failed) process.exitCode = 1;
}

const args = process.argv.slice(2);
if (!args.length || (args.length === 1 && ["--help", "-h"].includes(args[0]))) {
  console.log(`Usage: upload-many.mjs [--retention temp|release] [--confirm-release] [--force] <file> ...
Prints one JSON record per file and a summary. Signer rate limits stop the batch.
--force lifts the local ${MAX_FILES} file / 1 GiB budget only.
Permanent uploads require --confirm-release and UPLOAD_RELEASE_TOKEN.`);
} else {
  try {
    await uploadMany(args);
  } catch (err) {
    console.error(`upload-many: ${err.message}`);
    process.exitCode = 1;
  }
}
