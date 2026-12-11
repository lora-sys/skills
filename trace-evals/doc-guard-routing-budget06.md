# Routing benchmark

Discovery and execution are reported separately. Repeat counts are shown in the table.
Installed skill copies exclude `evals/`, so the candidate cannot read the answer key.

| Case | Arm | Route hits | lora loaded | Errors | Mean cost USD |
|---|---|---:|---:|---:|---:|
| R12 | discovery | 2/2 | 2/2 | 2 | 0.6568 |
| R12 | execution | 2/2 | 2/2 | 2 | 0.6522 |
| R13 | discovery | 2/2 | 2/2 | 1 | 0.592 |
| R13 | execution | 2/2 | 2/2 | 1 | 0.5957 |

## Per-run checks

### R12 / discovery / repeat 1
- exit: 1
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-guard ran: True; debug loaded: False
- playbooks opened: documentation
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.605576
- trace: `trace-evals/routing-traces/budget06/R12/discovery/repeat-1.stdout.jsonl`

### R12 / discovery / repeat 2
- exit: 1
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-guard ran: True; debug loaded: False
- playbooks opened: documentation, eval
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.7079360000000001
- trace: `trace-evals/routing-traces/budget06/R12/discovery/repeat-2.stdout.jsonl`

### R12 / execution / repeat 1
- exit: 1
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-guard ran: True; debug loaded: False
- playbooks opened: documentation, eval
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.7005680000000001
- trace: `trace-evals/routing-traces/budget06/R12/execution/repeat-1.stdout.jsonl`

### R12 / execution / repeat 2
- exit: 1
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-guard ran: True; debug loaded: False
- playbooks opened: documentation
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.6038530000000001
- trace: `trace-evals/routing-traces/budget06/R12/execution/repeat-2.stdout.jsonl`

### R13 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-guard ran: False; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.551355
- trace: `trace-evals/routing-traces/budget06/R13/discovery/repeat-1.stdout.jsonl`

### R13 / discovery / repeat 2
- exit: 1
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-guard ran: False; debug loaded: False
- playbooks opened: code-cleanup
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.632584
- trace: `trace-evals/routing-traces/budget06/R13/discovery/repeat-2.stdout.jsonl`

### R13 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-guard ran: False; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.5897490000000001
- trace: `trace-evals/routing-traces/budget06/R13/execution/repeat-1.stdout.jsonl`

### R13 / execution / repeat 2
- exit: 1
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-guard ran: False; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.6015969999999999
- trace: `trace-evals/routing-traces/budget06/R13/execution/repeat-2.stdout.jsonl`

