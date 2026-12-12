---
doc_type: markdown
id: DOC-TRACE-EVALS-DOC-QUALITY-EVIDENCE-PROMPTS-MD
owner: lora-sys
status: active
---

# Pilot prompts

## Common preface

Use only the supplied source packet. Preserve every critical fact, including numbers, identifiers, negations, scope, modality, exceptions, and uncertainty. Do not invent facts or resolve open questions. Write for the stated reader and reader task.

## A

Write the requested document from the source packet. Return only the document.

## B

Start from draft A. Fix every doc-guard error. Review each warning and keep it only when the source packet shows it is a false positive. Make only changes needed to resolve valid findings.

## C reviewer

Review the draft against the source packet, document-type contract, reader task, and rubric. Return findings only as JSON. Each finding includes dimension, severity, exact draft span, source fact IDs, reason, and minimal proposed edit.

## C editor

Apply valid reviewer findings. Preserve all critical facts and source scope. Make the smallest set of edits that resolves the findings.

## C2

Apply a conservative semantic edit. Improve conclusion-first, structure, emphasis, logical progression, and redundancy only. Do not delete or rewrite sentences containing numbers, identifiers, negations, mandatory verbs, exceptions, or uncertainty.

## C3

Restore missing numbers, mandatory verbs, and negations using exact source sentences. Make no other changes.

## Judge

Score eight dimensions from 0 to 4. Give one short reason per dimension. List critical fact losses and unsupported claims. Do not infer the production condition. Return JSON only.
