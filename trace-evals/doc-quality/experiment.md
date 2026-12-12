---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-EXPERIMENT-MD
owner: lora-sys
status: active
---

# Document quality pilot

Status: completed prototype. The automatic semantic editor did not pass the release gate.

## Method

- Corpus: 24 accessible public documents; six types. The corrected pilot used six documents, one per type.
- Raw material: headings removed and the opening paragraph buried.
- Conditions: A ordinary draft; B lint-only; C semantic review plus lint; C2 conservative semantic edit; C3 C plus deterministic fact repair; D human original excerpt.
- Judges: two independent model sessions per candidate, blinded by random IDs. These are not human expert judges.
- Rubric: eight dimensions, 0-4. The primary composite uses conclusion-first, structure, logical progression, emphasis, evidence, and redundancy/fluff.

## Results

| Condition | Communication | Fact preservation | Critical failures |
|---|---:|---:|---:|
| A | 2.36 | 2.58 | 19 |
| B | 2.44 | 2.58 | 18 |
| C | 2.54 | 2.00 | 29 |
| C2 | 2.42 | 2.08 | 24 |
| C3 | 2.54 | 2.00 | 30 |
| D | 1.57 | 2.33 | 31 |

- C minus B: +0.097, bootstrap 95% CI [-0.222, +0.389].
- C2 minus B: -0.028, 95% CI [-0.208, +0.167].
- C3 minus B: +0.097, 95% CI [-0.222, +0.389].
- Within-one judge agreement: 0.990. ICC(2,1): 0.825.
- The human original excerpts score low on the artificial contract because they are source documents, not validated polished gold standards.

## Deterministic fact gate

The fact gate compares counts of numbers, mandatory verbs, and negations. It catches seeded number loss and `must` to `may` drift that lint-only misses. All agent conditions failed the same two source-preservation cases before exact repair. Exact repair passed the deterministic gate but did not improve blind fact scores.

## Decision

Do not ship automatic semantic rewriting. Ship `doc-studio` as a human-in-the-loop workflow:

1. Build a source packet and fact ledger.
2. Draft with the agent.
3. Generate semantic findings only.
4. Require human application or approval.
5. Run the fact gate and `doc-guard`.
6. Audit samples against the rubric.

## Limitations

- No human expert judges participated.
- The corpus is English-only.
- Public source documents are not a validated professional gold set.
- Reader-task timing uses model latency as a proxy, not human completion time.
- The sample is six documents; the result is provisional and fails the predeclared release threshold.
