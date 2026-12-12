---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-REPO-AUDIT-20261212-MD
owner: lora-sys
status: active
---

# Repository documentation audit

Date: 2026-12-12. Scope: `AGENTS.md`, `README.md`, and every file under `docs/`.

## Toolchain

The audit integrated markdownlint-cli2 0.24.2, Vale 3.31.0 with Google 0.7.3, Microsoft 0.15.3, write-good 0.5.2, proselint 0.4.2, and vale-ai-tells 1.37.0, lychee 0.24.2 offline, check-jsonschema 0.40.0, and Frictionless 5.21.0. Versions, sources, licenses, and disabled noisy rules are recorded in `skills/doc-studio/references/toolchain.md`. The public-standard traceability map is in `skills/doc-studio/references/standards-map.md`.

## Before

- doc-guard: 0 errors, 6 warnings.
- Semantic review: 82 findings, including 3 critical, 42 major, and 37 minor.
- Main gaps: conclusion-first, emphasis, evidence traceability, logical progression, and current-versus-historical separation.

## Changes

- Added short answer sections to AGENTS, README, skill governance, Pstack coverage, engineering workflow, and the historical token eval draft.
- Separated current policy from historical evidence.
- Replaced dense enumerations with short lists.
- Added mature tool adapters and calibration rules.
- Fixed Markdown structure, prose style, and local-link findings.
- Corrected the migration policy wording to exclude `poteto-mode` explicitly.

## After

- Mature toolchain audit: 0 findings across doc-guard, markdownlint, Vale, lychee, and check-jsonschema.
- Calibrated semantic review: 44 findings, including 0 critical, 10 major, and 34 minor.
- Repeated semantic review showed score variance and one missing dimension in a model response. This confirms that model review is advisory and requires human confirmation.

## Commands

```bash
python3 skills/doc-studio/scripts/audit.py AGENTS.md README.md docs --format json
python3 skills/doc-guard/scripts/check.py AGENTS.md README.md docs --format json
```

## Conclusion

The deterministic layer is clean. The documents now answer the reader's main question earlier and separate current rules from historical evidence. Remaining semantic findings are mostly minor editorial or evidence improvements. The audit does not claim professional human equivalence because no blind human expert review was performed.
