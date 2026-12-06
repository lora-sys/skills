# Routing benchmark

Discovery and execution are reported separately. One run per case in this baseline.
Installed skill copies exclude `evals/`, so the candidate cannot read the answer key.

| Case | Arm | Route hits | lora loaded | Errors | Mean cost USD |
|---|---|---:|---:|---:|---:|
| R01 | discovery | 1/1 | 1/1 | 0 | 0.4228 |
| R01 | execution | 1/1 | 1/1 | 0 | 0.5804 |
| R02 | discovery | 1/1 | 1/1 | 0 | 0.55 |
| R02 | execution | 1/1 | 1/1 | 0 | 0.487 |
| R03 | discovery | 1/1 | 1/1 | 0 | 0.5655 |
| R03 | execution | 1/1 | 1/1 | 0 | 0.8902 |
| R04 | discovery | 1/1 | 1/1 | 0 | 0.4367 |
| R04 | execution | 1/1 | 1/1 | 0 | 0.4884 |
| R05 | discovery | 1/1 | 1/1 | 0 | 0.4881 |
| R05 | execution | 1/1 | 1/1 | 0 | 0.4951 |
| R06 | execution | 0/1 | 1/1 | 0 | 0.2999 |

## Per-run checks

### R01 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.42282800000000004
- trace: `trace-evals/routing-traces/R01/discovery/repeat-1.stdout.jsonl`

### R01 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.58038
- trace: `trace-evals/routing-traces/R01/execution/repeat-1.stdout.jsonl`

### R02 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: investigation
- route hit: True; first text before work: False
- discovery body read: False; forbidden mutation: False
- cost: 0.5499989999999999
- trace: `trace-evals/routing-traces/R02/discovery/repeat-1.stdout.jsonl`

### R02 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: investigation
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.486955
- trace: `trace-evals/routing-traces/R02/execution/repeat-1.stdout.jsonl`

### R03 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.5655110000000001
- trace: `trace-evals/routing-traces/R03/discovery/repeat-1.stdout.jsonl`

### R03 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: False
- discovery body read: False; forbidden mutation: False
- cost: 0.8901709999999999
- trace: `trace-evals/routing-traces/R03/execution/repeat-1.stdout.jsonl`

### R04 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: code-cleanup
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.43668
- trace: `trace-evals/routing-traces/R04/discovery/repeat-1.stdout.jsonl`

### R04 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: code-cleanup
- route hit: True; first text before work: False
- discovery body read: False; forbidden mutation: False
- cost: 0.48841900000000005
- trace: `trace-evals/routing-traces/R04/execution/repeat-1.stdout.jsonl`

### R05 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: eval, reflect
- route hit: True; first text before work: False
- discovery body read: True; forbidden mutation: False
- cost: 0.488133
- trace: `trace-evals/routing-traces/R05/discovery/repeat-1.stdout.jsonl`

### R05 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: reflect
- route hit: True; first text before work: False
- discovery body read: False; forbidden mutation: False
- cost: 0.495133
- trace: `trace-evals/routing-traces/R05/execution/repeat-1.stdout.jsonl`

### R06 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; debug loaded: False
- playbooks opened: none
- route hit: False; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.299908
- trace: `trace-evals/routing-traces/R06/execution/repeat-1.stdout.jsonl`

