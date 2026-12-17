# Routing benchmark

Discovery and execution are reported separately. Repeat counts are shown in the table.
Installed skill copies exclude `evals/`, so the candidate cannot read the answer key.

| Case | Arm | Route hits | lora loaded | Errors | Mean cost USD |
|---|---|---:|---:|---:|---:|
| R20 | discovery | 1/1 | 0/1 | 0 | 0.7275 |
| R20 | execution | 1/1 | 1/1 | 0 | 0.4285 |

## Per-run checks

### R20 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: false; doc-guard: false; doc-studio: false; oil-ux: false; oil-write: true; pyramid: true; debug: false
- playbooks opened: none
- route hit: true; first text before work: true
- final draft checks: final delivery: true; facts preserved: true; response facts preserved: true; no interview restart: true; loaded before draft: true
- discovery body read: false; forbidden mutation: false
- cost: 0.7274780000000001
- trace: `trace-evals/routing-traces/R20/discovery/repeat-1.stdout.jsonl`

### R20 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard: false; doc-studio: false; oil-ux: false; oil-write: true; pyramid: true; debug: false
- playbooks opened: none
- route hit: true; first text before work: true
- final draft checks: final delivery: true; facts preserved: true; response facts preserved: true; no interview restart: true; loaded before draft: true
- discovery body read: false; forbidden mutation: false
- cost: 0.428517
- trace: `trace-evals/routing-traces/R20/execution/repeat-1.stdout.jsonl`
