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
- Local overlays: `lora-en-v1.1`, `lora-zh-v1.1`

## Vendored files

- `vendor/naturable-rules@1.2.0/src/engine.js`
- `vendor/naturable-rules@1.2.0/src/heuristics.js`
- `vendor/naturable-rules@1.2.0/src/fix.js`
- `vendor/naturable-rules@1.2.0/src/score.js`
- `vendor/naturable-rules@1.2.0/src/text.js`
- `assets/ai-style/en.json`
- `assets/ai-style/zh.json`
- `assets/ai-style/local-en.json`
- `assets/ai-style/local-zh.json`
- `assets/ai-style/profiles.json`

The local wrapper combines the vendored engine, pristine upstream packs, visible local overlays, and scenario profiles. It runs locally without a hosted service or model classifier.

## Licenses

Engine code uses the MIT license. Keep the license at `vendor/naturable-rules@1.2.0/LICENSE`.

Rule data uses CC BY 4.0. Keep the license notice at `vendor/naturable-rules@1.2.0/LICENSE-DATA.md`.

Attribution: rules from Naturable (https://naturable.app), CC BY 4.0.

## Update rule

Update the package, commit, engine version, rule pack versions, tests, and this file together. Keep the upstream `en.json` and `zh.json` files intact. Add local rules to `local-en.json` or `local-zh.json`. Record the false positive or missed issue, then run `python3 tools/ai_tone_benchmark.py` in the skills repository.
