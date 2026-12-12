---
doc_type: markdown
id: DOC-SKILLS-DOC-GUARD-REFERENCES-UPSTREAM-MD
owner: lora-sys
status: active
---

# Upstream provenance

`doc-guard` vendors the prose engine and rule packs from Naturable.

- Project: https://github.com/GUCCI-atlasv/naturable-rules
- Package: `naturable-rules@1.2.0`
- Commit: `af81a94b1c22a95ce8dbd3d6040b6a6460d6993d`
- Engine version: `3.0.0`
- English rules: `en-v1.1`
- Chinese rules: `zh-v1.1` (upstream labels this pack beta)

## Vendored files

- `vendor/naturable-rules@1.2.0/src/engine.js`
- `vendor/naturable-rules@1.2.0/src/heuristics.js`
- `vendor/naturable-rules@1.2.0/src/fix.js`
- `vendor/naturable-rules@1.2.0/src/score.js`
- `vendor/naturable-rules@1.2.0/src/text.js`
- `assets/ai-style/en.json`
- `assets/ai-style/zh.json`

The local wrapper loads the vendored engine and the visible rule packs. It does not call a hosted service and does not use a model to classify prose.

## Licenses

Engine code is MIT licensed. The license is preserved at `vendor/naturable-rules@1.2.0/LICENSE`.

Rule data is licensed under CC BY 4.0. The license notice is preserved at `vendor/naturable-rules@1.2.0/LICENSE-DATA.md`.

Attribution: Rules from Naturable (https://naturable.app), CC BY 4.0.

## Update rule

Update the package, commit, engine version, rule pack versions, tests, and this file together. Do not hand-edit individual rules in this skill. If a rule is wrong for this repository, record the false positive and evaluate an upstream fix or a documented local exclusion.
