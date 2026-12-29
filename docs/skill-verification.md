---
doc_type: markdown
id: DOC-SKILL-VERIFICATION
owner: lora-sys
status: active
---

# Skill verification ownership

## Purpose

Every skill must declare which tests and evals prove its behavior. The ownership map supports two directions:

- Top-down: start with a skill or module. The map lists its local tests, eval manifest, shared suites, and commands.
- Bottom-up: start with a test or eval file, find its owner skill, module, and shared consumers.

The map does not claim that every skill has adequate coverage. It exposes gaps so later work can focus on them.

## Commands

```bash
python3 tools/skill_test_map.py --check
python3 tools/skill_test_map.py --from-skill doc-guard
python3 tools/skill_test_map.py --from-test skills/doc-guard/tests/test_check.py
python3 tools/skill_test_map.py --gaps
python3 tools/skill_test_map.py --format json
```

## Ownership contract

- Local unit and integration tests live under `skills/<name>/tests/`.
- Each skill declares eval ownership in `skills/<name>/evals/manifest.json`.
- Shared regression suites live under `trace-evals/` and have one owner plus explicit consumers.
- A skill change runs its local tests, owned suites, and consumer suites.
- A shared-suite change runs every declared consumer.
- Do not copy one test across skills to simulate coverage. Reference the shared suite from each consumer manifest.
- A missing command or unrun suite remains a gap. Do not mark it passed because a related suite passed.

## Writing checks

- `doc-guard` checks document structure and compares drafts with the source. The AI-tone benchmark tests its style rules.
- `unslop` uses the same checks when it edits a draft for clarity and tone.
- Run `python3 tools/skill_test_map.py --gaps` to find skills that need tests.

## Limits

The map records existence and ownership, not statistical adequacy. A skill with one smoke test can still need adversarial, public, or human evaluation. Use the relevant evaluation protocol before claiming broad effectiveness.
