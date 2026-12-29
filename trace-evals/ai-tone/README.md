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
python3 -m unittest tools.test_ai_tone_benchmark
python3 tools/ai_tone_benchmark.py --verbose --breakdown --output /tmp/ai-tone-report.json
```

The curated corpus is `trace-evals/ai-tone/corpus.json`. The minimal regression corpus is `trace-evals/ai-tone/adversarial.json`. The adversarial protocol is `trace-evals/ai-tone/evaluation-protocol.md`, and the measured results are `trace-evals/ai-tone/adversarial-results.md`. The corpora contain paired clean and seeded cases, English, Chinese, and mixed-language text, span labels, and critical-content preservation checks. The runner also tests every regular expression rule's before and after examples.

## Metrics

- Seeded-case recall and expected-rule recall.
- Precision across expected and unexpected findings.
- Exact and overlapping span recall.
- Clean-control pass rate and false-positive rate.
- Preservation of numbers, names, identifiers, code, URLs, citations, negation, modality, uncertainty, dates, and quoted text.
- Wilson 95 percent intervals for seeded recall, clean-control pass rate, precision, and span overlap recall.
- Per-profile and per-language breakdowns with `--breakdown`.
- Per-rule smoke pass rate.

Thresholds live in the corpus. A failed threshold blocks the check. Do not lower a threshold to make a run pass.

## Limits

This small corpus cannot establish precision on all repository prose or replace human review. The public pilot and Vale comparison are complete, but human agreement remains unverified. Semantic rewrites stay advisory. Automatic fixes must preserve critical content.
