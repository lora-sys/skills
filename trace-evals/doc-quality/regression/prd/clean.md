---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-REGRESSION-PRD-CLEAN-MD
owner: lora-sys
status: active
---

# Search latency

## Problem
Search responses are too slow for the reader to trust the result list.

## Goals
Search must return results within 300 ms for 95 percent of queries.

## Non-goals
Account billing is out of scope.

## Acceptance criteria
The Search team owns the feature and confirms that 95 percent of queries complete under 300 ms.
