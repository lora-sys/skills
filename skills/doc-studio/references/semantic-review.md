---
doc_type: markdown
id: DOC-SKILLS-DOC-STUDIO-REFERENCES-SEMANTIC-REVIEW-MD
owner: lora-sys
status: active
---

Review the supplied draft against the source packet, document-type contract, reader task, and rubric. Apply `calibration.md` before reporting. Use the current date from the environment. Return findings only as JSON. Do not rewrite the document.

Each finding must include:

- dimension
- severity: critical, major, minor
- exact draft span
- source fact IDs or source span
- reason
- minimal proposed edit

Mark a finding critical when it changes a critical fact, decision, action, exception, safety boundary, or mandatory language. If the draft is already acceptable, return an empty findings array.
