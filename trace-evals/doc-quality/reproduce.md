---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-REPRODUCE-MD
owner: lora-sys
status: active
---

# Reproduce the pilot

1. Download the six pilot URLs from `corpus-manifest.json` and extract coherent excerpts of at most 5,000 characters.
2. Create raw notes by removing headings and moving the opening paragraph to the end.
3. Generate A, B, C, C2, and C3 with the prompts in `evidence/prompts.md`.
4. Run `skills/doc-guard/scripts/check.py` and `fact_gate.py` on every candidate.
5. Randomize candidate IDs and run two independent judge sessions per candidate.
6. Aggregate the eight scores and the six-dimension communication composite.
7. Bootstrap document-level paired differences with 10,000 resamples and seed 20261211.

The repository stores aggregate judgments, fact-gate results, candidate hashes, and prompts. Full public-document excerpts are not redistributed; use the URLs in the corpus manifest.
