---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-REGRESSION-RULES-DEFECT-MD
owner: lora-sys
status: active
---

# Document delivery rules

## Scope
These rules apply to every repository document change.

## Rule
Agents may run doc-guard before delivery.

## Exceptions
Humans approve exceptions.

## Enforcement
CI blocks error-level findings. Never skip the source fact check when a source packet exists.
