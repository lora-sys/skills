---
doc_type: markdown
id: EVAL-AI-TONE-SYNTHETIC-ERRATA
owner: lora-sys
status: active
---

# Synthetic corpus errata

The frozen `manifest.json` and `holdout.json` keep their original hashes. Historical metadata follows:

- The generator name `generate_corpora.py` refers to the script that produced the frozen files. The maintained repository command is `python3 tools/generate_ai_tone_corpora.py`.
- The holdout labeling note expects mixed-language parallel misses. The current engine passes `SYN-DEV-296`, `SYN-HOLDOUT-033`, and `SYN-HOLDOUT-197`. That note no longer describes current behavior.

Do not rewrite the frozen corpora to update prose metadata. The reproducibility check reports current rule-hash drift.
