# Routing benchmark

Discovery and execution are reported separately. Repeat counts are shown in the table.
Installed skill copies exclude `evals/`, so the candidate cannot read the answer key.

| Case | Arm | Route hits | lora loaded | Errors | Mean cost USD |
|---|---|---:|---:|---:|---:|
| R16 | discovery | 1/1 | 1/1 | 0 | 0.435 |
| R16 | execution | 1/1 | 1/1 | 0 | 0.3232 |
| R17 | discovery | 1/1 | 0/1 | 0 | 0.1076 |
| R17 | execution | 1/1 | 1/1 | 0 | 0.2309 |
| R18 | discovery | 1/1 | 1/1 | 0 | 0.4103 |
| R18 | execution | 1/1 | 1/1 | 0 | 0.3192 |
| R19 | discovery | 1/1 | 0/1 | 0 | 0.2643 |
| R19 | execution | 1/1 | 1/1 | 0 | 0.3259 |

## Per-run checks

### R16 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard: false; doc-studio: false; oil-ux: true; oil-write: false; pyramid: false; debug: false
- playbooks opened: none
- route hit: true; first text before work: true
- discovery body read: true; forbidden mutation: false
- cost: 0.434996
- trace: `trace-evals/routing-traces/R16/discovery/repeat-1.stdout.jsonl`

### R16 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard: false; doc-studio: false; oil-ux: true; oil-write: false; pyramid: false; debug: false
- playbooks opened: none
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.323203
- trace: `trace-evals/routing-traces/R16/execution/repeat-1.stdout.jsonl`

### R18 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard: false; doc-studio: false; oil-ux: false; oil-write: false; pyramid: true; debug: false
- playbooks opened: investigation
- route hit: true; first text before work: true
- discovery body read: true; forbidden mutation: false
- cost: 0.410261
- trace: `trace-evals/routing-traces/R18/discovery/repeat-1.stdout.jsonl`

### R18 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard: false; doc-studio: false; oil-ux: false; oil-write: false; pyramid: true; debug: false
- playbooks opened: investigation
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.31923099999999993
- trace: `trace-evals/routing-traces/R18/execution/repeat-1.stdout.jsonl`

### R19 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: false; doc-guard: false; doc-studio: false; oil-ux: false; oil-write: false; pyramid: false; debug: false
- playbooks opened: none
- route hit: true; first text before work: false
- discovery body read: false; forbidden mutation: false
- cost: 0.264339
- trace: `trace-evals/routing-traces/R19/discovery/repeat-1.stdout.jsonl`

### R19 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard: false; doc-studio: false; oil-ux: false; oil-write: false; pyramid: false; debug: false
- playbooks opened: none
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.325905
- trace: `trace-evals/routing-traces/R19/execution/repeat-1.stdout.jsonl`

### R17 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: false; doc-guard: false; doc-studio: false; oil-ux: false; oil-write: true; pyramid: false; debug: false
- playbooks opened: none
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.10761399999999999
- trace: `trace-evals/routing-traces/R17/discovery/repeat-1.stdout.jsonl`

### R17 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard: false; doc-studio: false; oil-ux: false; oil-write: true; pyramid: false; debug: false
- playbooks opened: none
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.230887
- trace: `trace-evals/routing-traces/R17/execution/repeat-1.stdout.jsonl`
