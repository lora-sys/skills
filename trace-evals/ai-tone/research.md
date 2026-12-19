---
doc_type: markdown
id: EVAL-AI-TONE-RESEARCH
owner: lora-sys
status: active
---

# Writing-naturalness research

## Conclusion

Treat formulaic prose as an editorial defect, not proof of authorship. Use deterministic rules for observable surface patterns. Route claims, specificity, tone, and structure to semantic review. Keep human judgment for intentional rhetoric and domain register.

The canonical doc-guard command-line tool runs the vendored Naturable engine with local scenario overlays without scoring authorship or supporting detector evasion.

## Comparable systems

| System | Reusable idea | Limit |
|---|---|---|
| Vale | Scoped styles, project vocabularies, block ignores, mature rule packages | Community rules need local calibration |
| textlint | Markup-aware rules and source positions | Japanese-centric defaults do not cover Chinese register |
| proselint | Small, testable prose checks | Document-level counts can distort example catalogs |
| write-good | Plain-language checks for weak wording | Style advice does not establish authorship |
| Naturable | Layered evidence, structure, artifact, and vocabulary rules | Practitioner guidance, not a scientific classifier |
| vale-ai-tells | Concrete lexical and phrasal warnings | Cannot assess semantic or structural defects |
| GitBook AI documentation guidance | Specificity, terminology, product detail, and technical accuracy | Vendor editorial guidance |

Sources: https://vale.sh/docs/, https://textlint.github.io/, https://github.com/amcleather/proselint, https://github.com/errata-ai/write-good, https://naturable.app/en/signs-of-ai-writing/, https://github.com/tbhb/vale-ai-tells, https://www.gitbook.com/blog/fix-ai-generated-documentation

## Pattern layers

1. Assistant residue and meta-discourse.
2. Empty setup before the real point.
3. Abstract or promotional vocabulary.
4. Mechanical connectors and outline order.
5. Formulaic contrast and parallelism.
6. Puffery, superlatives, and inflated significance.
7. Vague attribution and unsupported generality.
8. Uniform rhythm and repetitive paragraph architecture.
9. Generic summary or uplift ending.
10. Formatting and heading artifacts.
11. Missing specificity and wrong register.

Sources: https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing, https://naturable.app/zh-cn/learn/common-patterns-in-chinese-ai-copy/, https://naturable.app/zh-cn/learn/how-to-remove-ai-tells/, https://docs.vale.sh/guides/ai-review

## Evaluation evidence

HC3, RAID, M4, MAGE, RealDet, MultiSocial, and WETBench label authorship or generation conditions. They do not provide span-level gold labels for these editorial rules. ALPrompt is a password-protected prompt benchmark.

The local benchmark uses paired clean and seeded cases, span overlap, precision, Wilson intervals, per-rule smoke tests, and critical-content preservation. Human agreement and a public holdout remain unverified.

Sources: https://arxiv.org/abs/2301.07534, https://arxiv.org/abs/2406.08477, https://arxiv.org/abs/2305.19286, https://arxiv.org/abs/2406.11655

## Design decisions

- Put repository-specific rules in visible local overlays and leave upstream packs unchanged.
- Use scenario profiles to turn off or demote rules that conflict with the genre.
- Keep vocabulary findings advisory because the tool checks wording rather than authorship.
- Preserve numbers, code, URLs, citations, negation, modality, and quoted text during automatic fixes.
- Report source positions in Unicode scalar units.
- Ignore quoted example blocks in rule catalogs.
- Keep semantic edits advisory and require human approval for meaning changes.

## Limits

The curated corpus cannot establish performance on all repository prose. The Chinese pack remains beta. Public detector results vary by tool, language, domain, text length, and model version. No detector score should decide authorship, misconduct, employment, grading, or publication on its own.

Sources: https://openai.com/index/new-ai-classifier-for-indicating-ai-written-text/, https://arxiv.org/abs/2303.11156, https://www.pangram.com/blog/is-pangram-accurate
