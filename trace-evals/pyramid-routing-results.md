---
doc_type: markdown
id: DOC-PYRAMID-ROUTING-RESULTS
owner: lora-sys
status: active
---

# Pyramid routing results

Date: 2026-12-17. Model: `stepfun-cn/step-5[1m]`. The benchmark used clean sessions and project-local skill copies. Discovery received only the task. Execution was told to load lora-mode first.

## Result

| Case | Arm | Route hit | Cost USD | Evidence |
|---|---|---|---:|---|
| R21 | discovery | PASS | 0.4233 | `pyramid-traces-v3/R21/discovery` |
| R21 | execution | PASS | 0.5548 | `pyramid-traces-v4/R21/execution` |
| R22 | discovery | PASS | 0.4010 | `pyramid-traces-r22-final/R22/discovery` |
| R22 | execution | PASS | 0.5185 | `pyramid-traces-r22-final/R22/execution` |
| R23 | discovery | PASS | 0.6623 | `pyramid-traces-final/R23/discovery` |
| R23 | execution | PASS | 0.4143 | `pyramid-traces-final/R23/execution` |
| R24 | discovery | PASS | 0.2585 | `pyramid-traces-final/R24/discovery` |
| R24 | execution | PASS | 0.2840 | `pyramid-traces-final/R24/execution` |

All 8 case-arms hit the expected route. Raw JSONL, stderr, and summary JSON remain in the local session scratch directory and are not repository artifacts.

## Observed behavior

- R21 discovery loaded lora-mode, backend-feature, pyramid-thinking, and the integration playbook before implementation.
- R21 execution loaded both task and thinking playbooks before writing code. The run reached its budget afterward, so this result verifies routing, not a completed CSV implementation.
- R22 execution loaded debug, bug-fix, pyramid-thinking, and the integration playbook. It reproduced an ISO-string time comparison defect, added a failing regression test, fixed time normalization, and rerun the tests and original reproduction. The final response separated the observed failure from the inferred root cause.
- R23 execution produced a conclusion-first report with one point per page and separated pilot expectations from current evidence.
- R24 omitted pyramid-thinking. The diff covered the local edit and its focused verification.

## Failures that led to fixes

1. The first default route referred to the method without specifying `skill:pyramid-thinking`. R21 missed the target in both arms. Each relevant task entry now references the skill.
2. The second run loaded the skill but did not open its playbook. The skill now explicitly requires reading the integration playbook before applying the method.
3. R22 initially failed because the benchmark fixture omitted `debug`, although bug-fix requires it. The fixture now installs debug and architecture-design. R22 passed after the fixture correction.

## R16–R24 regression rerun

The user requested a full regression run. R16–R24 ran in clean sessions with two repeats per arm: 36 assigned runs. The initial scorer reported 35/36 route hits and zero forbidden mutations. Raw transcript review found one false positive and one false negative:

- R20 discovery repeat 1 added a whole-thesis confirmation gate. The pending-author detector now rejects `尚待作者确认`, `请确认全文主观点`, and confirmation requests attached to `待作者补充`. Localized body markers remain valid.
- R22 execution repeat 2 read `debug/SKILL.md` through the execution fallback. Debug detection now counts that read like the other skill detectors.

The confirmed-draft integration contract now states that confirmed facts can support the governing conclusion without another whole-article approval gate. R24 now provides the `isNone` helper named by its task.

| Follow-up | Assigned | Route hits | Completed task evidence |
|---|---:|---:|---|
| R17/R20 writing regression | 8 | 8 | R17 stayed in interview; R20 delivered directly without a whole-thesis gate |
| R21/R23/R24 completion and fixture rerun | 6 | 6 | R21 completed in both arms; R23 discovery completed; R24 used `isNone` in both arms |
| R22 execution completion | 1 | 1 | Failing-before and passing-after tests, real export checks, final root-cause report |
| R21/R23 higher-budget rerun | 4 | 4 | R21 completed in both arms; R23 discovery completed; R23 execution initially stopped before its final response |
| R23 execution final rerun at USD 3.00 | 1 | 1 | Complete three-page report, source ledger, document index, and final response; actual cost USD 1.2125 |

Across the main run and follow-ups, 56 runs cost USD 24.7456. The scorer reported 55/56 hits; the remaining R20 run failed for the confirmed reason above and passed on the original prompt after the fix. Every original R16–R24 case-arm has a passing run after the corrections.

R21 raw traces showed failing tests during development followed by 9/9 and 8/8 passing suites, plus real CLI checks. R22 raw traces showed the intended red-to-green sequence. R23 execution completed end-to-end on the higher-budget rerun. It delivered three conclusion-titled pages and a source ledger that separates facts from inferences and unknowns. Document checks passed. The final response lists the remaining management approvals and the unavailable Vale check.

## Independent review fixes

The pre-PR review found five defects. The following repairs were applied before opening the PR:

1. The global default now applies to every non-trivial task, with explicit conditional reminders on Web and refactor routes. R25 and R26 cover those paths; R27 covers a trivial CLI edit.
2. Debug detection now matches `debug/SKILL.md`, not any project path containing `debug`.
3. R21–R23 discovery accepts a skill call or the integration playbook, but rejects a skill-body read.
4. R21 requires both task and thinking playbooks before the first file mutation.
5. R20 rejects whole-thesis confirmation gates while allowing localized markers such as `[待作者补充：请确认事故场景]`.

The pyramid skill now requires reading its integration playbook before any other tool call and states the exact relative path. Verification passes then found and fixed the remaining scorer gaps: failed Read requests no longer count as loaded playbooks, Bash file writes include interpreter and install commands, debug requires a canonical skill root, R25/R26 discovery requires the task playbook, and R26 enforces routing before the first refactor mutation. R25 now describes the explicit conditional reminder accurately.

| Case | Arm | Final route result | Task evidence |
|---|---|---|---|
| R25 | discovery | PASS | Loaded the canonical thinking playbook before interface writes; budget stopped before final delivery |
| R25 | execution | PASS | Loaded all required routes before interface writes; budget stopped before final delivery |
| R26 | discovery | PASS | Completed the behavior-preserving refactor with tests |
| R26 | execution | PASS | Completed the behavior-preserving refactor with tests |
| R27 | discovery | PASS | Changed only help text; no pyramid skill |
| R27 | execution | PASS | Changed only help text; no pyramid skill |

Saved R21–R23 traces were rescored with the final evaluator and still pass. The review-fix evals added 28 runs and USD 16.2224; the cumulative total is 84 runs and USD 40.9680.

## Deterministic checks

- `python3 -m unittest discover -s tools -p 'test_*.py'`: 163 tests passed.
- `python3 tools/skill_audit.py`: 0 errors, 0 warnings.
- Route, reference, host policy, Pstack coverage, text inventory, and preregistration checks passed.
- `bash tools/run_doc_guard_ci.sh --skip-install`: all checks passed.
- `python3 tools/check_skill_drift.py`: 0 drifted files across 5 install roots.

## Limits

These are routing and selected execution probes, not a full product-quality evaluation. R16–R20 regression was run; held-out EVALS were not modified. Human blind review was not run. Some earlier R21/R23 runs stopped at the budget and were rerun with a higher budget; R23 execution then completed end-to-end.
