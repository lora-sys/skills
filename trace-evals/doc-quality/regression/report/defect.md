---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-REGRESSION-REPORT-DEFECT-MD
owner: lora-sys
status: active
---

# Latency experiment

## Method

The same benchmark ran 30 times against the candidate build.

## Evidence

The measured p95 values were 480 ms before the change and 210 ms after it.

## Limitations

The sample is small. Do not generalize the result to production traffic.

## Result

Across 30 runs, p95 latency fell from 480 ms to 210 ms.
