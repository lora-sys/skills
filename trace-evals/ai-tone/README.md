---
doc_type: markdown
id: EVAL-AI-TONE-README
owner: lora-sys
status: active
---

# Writing-naturalness benchmark

This benchmark measures scenario-aware prose rules. It does not estimate AI authorship.

## Run

```bash
python3 tools/sync_ai_style_catalog.py --check
python3 tools/ai_tone_benchmark.py --verbose
```

The corpus is `trace-evals/ai-tone/corpus.json`. It contains paired clean and seeded cases, English, Chinese, and mixed-language text, span labels, and critical-content preservation checks. The runner also tests every regular expression rule's before and after examples.

## Metrics

- Seeded-case recall and expected-rule recall.
- Precision across expected and unexpected findings.
- Exact and overlapping span recall.
- Clean-control pass rate and false-positive rate.
- Preservation of numbers, names, identifiers, code, URLs, citations, negation, modality, uncertainty, dates, and quoted text.
- Wilson 95 percent intervals for seeded recall and clean-control pass rate.
- Per-rule smoke pass rate.

Thresholds live in the corpus. A failed threshold blocks the check. Do not lower a threshold to make a run pass.

## Limits

This small corpus cannot establish precision on all repository prose or replace human review. Public authorship datasets lack span labels for these rules. Human agreement, a public holdout, and cross-tool conformance remain future work. Semantic rewrites stay advisory. Automatic fixes must preserve critical content.
