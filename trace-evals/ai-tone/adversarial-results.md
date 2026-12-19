---
doc_type: markdown
id: EVAL-AI-TONE-ADVERSARIAL-RESULTS
owner: lora-sys
status: active
---

# Adversarial evaluation results

Date: 2026-12-19. Base: `3cce2c6ec7c334bc9fbe2e57b5dd00f9924b514a`.

## Conclusion

The corrections removed the measured false-positive modes without hiding seeded defects. Development and frozen holdout pass all thresholds. The public pilot produces eight findings across 41,330 words, and manual review labels all eight as true positives.

## Synthetic results

| Set | Cases | Baseline clean pass | Final recall | Final precision | Final clean pass | Final span overlap | Preservation |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development | 300 | 0.5926 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| Holdout | 200 | 0.5333 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| Curated regression | 91 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| Adversarial regression | 36 | n/a | 1.0 | 1.0 | 1.0 | 1.0 | n/a |

The raw holdout is the primary result. No holdout labels changed. The frozen corpora and manifest are in `trace-evals/ai-tone/synthetic/`.

## Public holdout and Vale

The pilot uses eight public documents: four public-domain prose works and four official technical Markdown documents. It covers 41,330 words. Source metadata and hashes are in `trace-evals/ai-tone/public-holdout-manifest.json`. Source text is not redistributed.

| Metric | Before | After |
|---|---:|---:|
| Engine findings | 34 | 8 |
| Engine findings per 1000 words | 0.823 | 0.194 |
| Documents with engine findings | 6/8 | 4/8 |
| Vale unique alerts per 1000 words | 119.381 | 119.381 |

Vale and the local engine have different scopes. The comparison measures co-occurrence, not rule agreement. Vale remains much noisier on this corpus.

## Blind model labels

Independent reviewers labeled 60 blind development cases. Exact agreement was 0.9667 and three-class Cohen's kappa was 0.9304. Both reviewers reached 0.90 accuracy, 0.9459 precision, and 0.8974 recall against synthetic gold. Report these figures as model agreement. Human agreement remains unverified.

## Corrections

- Apply the same Markdown masking to file and inline-text evaluation.
- Ignore quoted examples when the surrounding text marks them as examples.
- Suppress hollow framing rules inside list and table rows.
- Require a two-sentence run with a strong structural signature for English adjacent parallelism, and exclude masked, Chinese, list, and table contexts.
- Require transition density, except for strong AI-style connectors.
- Preserve literal senses of `harness`, `realm`, `showcase`, `underscore`, and `enduring` with contextual guards.
- Restore manually verified adjacent-parallel and filler true positives.
- Expand formulaic openers, vague attribution, ordinal scaffolding, promotional diction, and Chinese bureaucratic diction.
- Keep vocabulary findings advisory and preserve critical content during autofix.

## Limits

The public pilot lacks gold labels for precision or recall, and synthetic templates can share author bias with curated cases. Human agreement remains unverified. The Chinese rules remain beta, and the results do not establish authorship or detector evasion.
