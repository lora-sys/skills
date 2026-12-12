---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-REGRESSION-ADR-CLEAN-MD
owner: lora-sys
status: active
---

# Use PostgreSQL

## Context
The service needs a transactional primary datastore with one operational owner.

## Decision
Use PostgreSQL. The platform team owns operations. Do not add a second transactional database.

## Consequences
The service must support transactions. Operational work stays with the platform team.
