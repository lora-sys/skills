---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-REGRESSION-EXPLANATION-DEFECT-MD
owner: lora-sys
status: active
---

# Cache behavior

## Purpose
The cache reduces repeated datastore reads while keeping tenant data separate.

## Mechanism
Each key includes the tenant ID. Entries expire after a TTL of a short time.

## Example
A cache hit returns the stored value without a datastore read.

## Caveats
Stale data is possible for up to a short time.
