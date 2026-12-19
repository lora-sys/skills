---
doc_type: markdown
id: EVAL-AI-TONE-PROTOCOL
owner: lora-sys
status: active
---

# Adversarial evaluation protocol

## Purpose

Measure whether the prose rules generalize beyond the curated regression corpus. The evaluation checks editorial defects, not AI authorship.

## Data separation

- Development data supplies mutation templates and failure examples.
- Holdout data uses different seeds and different template inventories. Freeze it before the first scored run.
- Public human-authored text measures false positives in a different distribution.
- Do not move holdout failures into development data. Fix the generic mechanism, then score the same holdout again.

## Synthetic data

Generate clean and seeded pairs across all profiles and supported languages. Seed defects with independent mutation operators, including assistant residue, formulaic framing, promotional diction, vague attribution, ordinal scaffolding, Chinese bureaucratic diction, and mixed-language parallelism. Add hard negatives for code, lists, tables, quotes, product names, normative rules, and domain terms.

```bash
python3 tools/generate_ai_tone_corpora.py --check --output-dir trace-evals/ai-tone/synthetic
```

## Public holdout

Record the source address, title, publisher, license or public-domain status, retrieval date, and SHA-256. Keep source text outside the repository. Report word counts, files with findings, findings per 1000 words, and a manual sample of true positives, false positives, and uncertain cases.

## Cross-tool comparison

Run the local engine and Vale on the same Markdown samples. Report overlap and disagreement. Different rule scopes make exact agreement unnecessary. The comparison exposes coverage gaps and false-positive modes.

## Blind labeling

Independent reviewers label a stratified sample without expected rule IDs. The sample command writes opaque IDs and keeps the source-ID mapping in a separate `.mapping.json` file. Do not give that mapping to reviewers. Use `defect`, `clean`, or `uncertain`. For the synthetic gold comparison, treat seeded and preservation cases as defects and clean cases as clean. Report exact agreement, Cohen's kappa, defect rates, and a confusion matrix. Do not report model agreement as human agreement.

```bash
python3 tools/ai_tone_agreement.py sample --corpus trace-evals/ai-tone/synthetic/dev.json --size 60 --seed 42 --output /tmp/blind.jsonl
python3 tools/ai_tone_agreement.py compare --left /tmp/left.jsonl --right /tmp/right.jsonl --output /tmp/agreement.json
```

## Metrics

Report sample counts, seeded-case recall, expected-rule recall, one-to-one span precision and overlap recall, clean-control pass rate, false-positive rate, preservation pass rate, and Wilson 95 percent intervals. Break results down by profile and language.

## Correction policy

Add a regression case after you understand the root cause. Prefer generic rule or profile changes over case-specific exceptions. Re-run development, holdout, public holdout, cross-tool comparison, tests, and the full pre-commit chain.
