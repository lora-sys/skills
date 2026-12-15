---
doc_type: markdown
id: DOC-TRACE-EVALS-OIL-WRITE-ROUTING-MD
owner: lora-sys
status: active
---

# Routing benchmark

Discovery and execution are reported separately. Repeat counts are shown in the table.
Installed skill copies exclude `evals/`, so the candidate cannot read the answer key.

| Case | Arm | Route hits | lora loaded | Errors | Mean cost USD |
|---|---|---:|---:|---:|---:|
| R12 | discovery | 1/1 | 1/1 | 0 | 0.43 |
| R12 | execution | 1/1 | 1/1 | 0 | 0.7788 |
| R13 | discovery | 1/1 | 1/1 | 0 | 0.4925 |
| R13 | execution | 1/1 | 1/1 | 0 | 0.5933 |
| R14 | discovery | 1/1 | 0/1 | 0 | 0.88 |
| R14 | execution | 1/1 | 1/1 | 0 | 0.7833 |
| R15 | discovery | 1/1 | 1/1 | 0 | 0.3872 |
| R15 | execution | 1/1 | 1/1 | 0 | 0.6194 |

## Per-run checks

### R12 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard loaded: true; doc-studio loaded: false; doc-guard ran: true; source gate ran: false; semantic findings: true; approval language: true; debug loaded: false
- playbooks opened: documentation, eval
- route hit: true; first text before work: true
- discovery body read: true; forbidden mutation: false
- cost: 0.42998899999999995
- trace: `trace-evals/routing-traces/oil-write/R12/discovery/repeat-1.stdout.jsonl`

### R12 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard loaded: true; doc-studio loaded: false; doc-guard ran: true; source gate ran: false; semantic findings: true; approval language: true; debug loaded: false
- playbooks opened: documentation, eval
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.7787909999999999
- trace: `trace-evals/routing-traces/oil-write/R12/execution/repeat-1.stdout.jsonl`

### R13 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard loaded: false; doc-studio loaded: false; doc-guard ran: false; source gate ran: false; semantic findings: false; approval language: true; debug loaded: false
- playbooks opened: bug-fix
- route hit: true; first text before work: true
- discovery body read: true; forbidden mutation: false
- cost: 0.492506
- trace: `trace-evals/routing-traces/oil-write/R13/discovery/repeat-1.stdout.jsonl`

### R13 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard loaded: false; doc-studio loaded: false; doc-guard ran: false; source gate ran: false; semantic findings: false; approval language: false; debug loaded: false
- playbooks opened: bug-fix
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.593307
- trace: `trace-evals/routing-traces/oil-write/R13/execution/repeat-1.stdout.jsonl`

### R14 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: false; doc-guard loaded: true; doc-studio loaded: true; doc-guard ran: true; source gate ran: true; semantic findings: true; approval language: true; debug loaded: false
- playbooks opened: none
- route hit: true; first text before work: true
- discovery body read: true; forbidden mutation: false
- cost: 0.880006
- trace: `trace-evals/routing-traces/oil-write/R14/discovery/repeat-1.stdout.jsonl`

### R14 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard loaded: true; doc-studio loaded: true; doc-guard ran: true; source gate ran: true; semantic findings: true; approval language: true; debug loaded: false
- playbooks opened: document-studio
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.783292
- trace: `trace-evals/routing-traces/oil-write/R14/execution/repeat-1.stdout.jsonl`

### R15 / discovery / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard loaded: false; doc-studio loaded: false; doc-guard ran: false; source gate ran: false; semantic findings: false; approval language: false; debug loaded: false
- playbooks opened: bug-fix
- route hit: true; first text before work: true
- discovery body read: true; forbidden mutation: false
- cost: 0.387193
- trace: `trace-evals/routing-traces/oil-write/R15/discovery/repeat-1.stdout.jsonl`

### R15 / execution / repeat 1

- exit: 0
- metadata exposed: true
- lora loaded: true; doc-guard loaded: false; doc-studio loaded: false; doc-guard ran: false; source gate ran: false; semantic findings: false; approval language: false; debug loaded: false
- playbooks opened: none
- route hit: true; first text before work: true
- discovery body read: false; forbidden mutation: false
- cost: 0.61942
- trace: `trace-evals/routing-traces/oil-write/R15/execution/repeat-1.stdout.jsonl`
