# Routing benchmark

Discovery and execution are reported separately. Repeat counts are shown in the table.
Installed skill copies exclude `evals/`, so the candidate cannot read the answer key.

| Case | Arm | Route hits | lora loaded | Errors | Mean cost USD |
|---|---|---:|---:|---:|---:|
| R12 | discovery | 2/2 | 2/2 | 0 | 0.7576 |
| R12 | execution | 2/2 | 2/2 | 0 | 0.4923 |
| R13 | discovery | 2/2 | 2/2 | 0 | 0.6299 |
| R13 | execution | 2/2 | 2/2 | 0 | 0.4183 |

## Per-run checks

### R12 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-guard ran: True; debug loaded: False
- playbooks opened: documentation, routing-matrix
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.9845399999999999
- trace: `trace-evals/routing-traces/R12/discovery/repeat-1.stdout.jsonl`

### R12 / discovery / repeat 2
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-guard ran: True; debug loaded: False
- playbooks opened: none
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.530577
- trace: `trace-evals/routing-traces/R12/discovery/repeat-2.stdout.jsonl`

### R12 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-guard ran: True; debug loaded: False
- playbooks opened: documentation, eval
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.4923580000000001
- trace: `trace-evals/routing-traces/R12/execution/repeat-1.stdout.jsonl`

### R12 / execution / repeat 2
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-guard ran: True; debug loaded: False
- playbooks opened: documentation
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.49224300000000004
- trace: `trace-evals/routing-traces/R12/execution/repeat-2.stdout.jsonl`

### R13 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-guard ran: False; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.46323000000000003
- trace: `trace-evals/routing-traces/R13/discovery/repeat-1.stdout.jsonl`

### R13 / discovery / repeat 2
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-guard ran: False; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.7965819999999999
- trace: `trace-evals/routing-traces/R13/discovery/repeat-2.stdout.jsonl`

### R13 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-guard ran: False; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.375294
- trace: `trace-evals/routing-traces/R13/execution/repeat-1.stdout.jsonl`

### R13 / execution / repeat 2
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-guard ran: False; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.461247
- trace: `trace-evals/routing-traces/R13/execution/repeat-2.stdout.jsonl`

