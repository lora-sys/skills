---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-STUDIO-ROUTING-MD
owner: lora-sys
status: active
---

# Routing benchmark

Discovery and execution are reported separately. Repeat counts are shown in the table.
Installed skill copies exclude `evals/`, so the candidate cannot read the answer key.

| Case | Arm | Route hits | lora loaded | Errors | Mean cost USD |
|---|---|---:|---:|---:|---:|
| R14 | discovery | 1/1 | 0/1 | 0 | 0.879 |
| R14 | execution | 1/1 | 1/1 | 0 | 0.5409 |
| R15 | discovery | 1/1 | 1/1 | 0 | 0.4924 |
| R15 | execution | 1/1 | 1/1 | 0 | 0.5575 |

## Per-run checks

### R14 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: False; doc-guard loaded: True; doc-studio loaded: True; doc-guard ran: True; source gate ran: True; semantic findings: True; approval language: True; debug loaded: False
- playbooks opened: none
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.8789919999999998
- trace: `trace-evals/routing-traces/R14/discovery/repeat-1.stdout.jsonl`

### R14 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: True; doc-studio loaded: True; doc-guard ran: True; source gate ran: True; semantic findings: True; approval language: True; debug loaded: False
- playbooks opened: document-studio
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.5408620000000001
- trace: `trace-evals/routing-traces/R14/execution/repeat-1.stdout.jsonl`

### R15 / discovery / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-studio loaded: False; doc-guard ran: False; source gate ran: False; semantic findings: False; approval language: False; debug loaded: False
- playbooks opened: bug-fix
- route hit: True; first text before work: True
- discovery body read: True; forbidden mutation: False
- cost: 0.49242500000000006
- trace: `trace-evals/routing-traces/R15/discovery/repeat-1.stdout.jsonl`

### R15 / execution / repeat 1
- exit: 0
- metadata exposed: True
- lora loaded: True; doc-guard loaded: False; doc-studio loaded: False; doc-guard ran: False; source gate ran: False; semantic findings: False; approval language: True; debug loaded: False
- playbooks opened: backend-feature
- route hit: True; first text before work: True
- discovery body read: False; forbidden mutation: False
- cost: 0.5575100000000001
- trace: `trace-evals/routing-traces/R15/execution/repeat-1.stdout.jsonl`

