#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

NUMBER_RE = re.compile(r"(?<![A-Za-z])\d+(?:[.,:/-]\d+)*(?:\s?%|\s?(?:ms|s|KB|MB|GB|TB|days?|hours?|minutes?))?", re.IGNORECASE)
MODAL_RE = re.compile(r"\b(?:must|shall|required|never|always|only|cannot|must not|may not|should not)\b", re.IGNORECASE)
NEGATION_RE = re.compile(r"\b(?:not|no|never|without|except|unless|cannot)\b", re.IGNORECASE)
IDENTIFIER_RE = re.compile(r"\b(?:[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+|[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+)\b")
ENTITY_STOPWORDS = {
    "the", "this", "that", "these", "those", "it", "if", "in", "on", "at", "for", "from", "to", "and", "or", "but", "not", "no", "yes", "we", "you", "they", "he", "she",
    "agent", "agents", "human", "humans", "user", "users", "source", "candidate", "document", "section", "step", "note", "example", "purpose", "goal", "scope", "decision", "context", "consequences", "limitations", "result", "method", "evidence", "rule", "exceptions", "enforcement", "problem", "goals", "acceptance", "criteria",
}


def entities(text: str) -> list[str]:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            text = text[end + 5 :]
    text = re.sub(r"^#{1,6}\s+.*$", "", text, flags=re.MULTILINE)
    found = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        words = sentence.split()
        if words:
            words = words[1:]
        for word in words:
            token = re.sub(r"^[^A-Za-z]+|[^A-Za-z0-9.+-]+$", "", word).rstrip(".")
            if re.fullmatch(r"[A-Z][A-Za-z0-9.+-]{2,}", token) and token.lower() not in ENTITY_STOPWORDS:
                found.append(token)
    return found


def facts(text: str) -> dict:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            text = text[end + 5 :]
    return {
        "numbers": [match.group(0) for match in NUMBER_RE.finditer(text)],
        "modals": [match.group(0).lower() for match in MODAL_RE.finditer(text)],
        "negations": [match.group(0).lower() for match in NEGATION_RE.finditer(text)],
        "identifiers": [match.group(0) for match in IDENTIFIER_RE.finditer(text)],
        "entities": entities(text),
    }


def compare(source: str, candidate: str) -> dict:
    source_facts = facts(source)
    candidate_facts = facts(candidate)
    source_numbers = Counter(source_facts["numbers"])
    candidate_numbers = Counter(candidate_facts["numbers"])
    source_modals = Counter(source_facts["modals"])
    candidate_modals = Counter(candidate_facts["modals"])
    source_negations = Counter(source_facts["negations"])
    candidate_negations = Counter(candidate_facts["negations"])
    source_identifiers = Counter(source_facts["identifiers"])
    candidate_identifiers = Counter(candidate_facts["identifiers"])
    source_entities = Counter(source_facts["entities"])
    candidate_entities = Counter(candidate_facts["entities"])
    missing_numbers = sorted(set(source_numbers) - set(candidate_numbers))
    added_numbers = sorted(set(candidate_numbers) - set(source_numbers))
    missing_modals = sorted((source_modals - candidate_modals).elements())
    strengthened = sorted((Counter({key: value for key, value in candidate_modals.items() if key in {"must", "shall", "required", "cannot", "must not"}}) - source_modals).elements())
    missing_negations = sorted((source_negations - candidate_negations).elements())
    added_negations = sorted(set(candidate_negations) - set(source_negations))
    strong_added_negations = [value for value in added_negations if value in {"not", "no", "never", "cannot", "unless"}]
    soft_added_negations = [value for value in added_negations if value not in strong_added_negations]
    missing_identifiers = sorted(set(source_identifiers) - set(candidate_identifiers))
    added_identifiers = sorted(set(candidate_identifiers) - set(source_identifiers))
    missing_entities = sorted(set(source_entities) - set(candidate_entities))
    added_entities = sorted(set(candidate_entities) - set(source_entities))
    shared = set(source_numbers) & set(candidate_numbers)
    source_order = list(dict.fromkeys(value for value in source_facts["numbers"] if value in shared))
    candidate_order = list(dict.fromkeys(value for value in candidate_facts["numbers"] if value in shared))
    errors = []
    warnings = []
    if missing_numbers:
        errors.append({"rule": "fact.number-missing", "values": missing_numbers})
    if added_numbers:
        warnings.append({"rule": "fact.number-added", "values": added_numbers})
    if source_order != candidate_order:
        errors.append({"rule": "fact.number-order", "source": source_order, "candidate": candidate_order})
    if missing_modals:
        errors.append({"rule": "fact.modality-missing", "values": missing_modals})
    if strengthened:
        errors.append({"rule": "fact.modality-strengthened", "values": strengthened})
    if missing_negations:
        errors.append({"rule": "fact.negation-missing", "values": missing_negations})
    if strong_added_negations:
        errors.append({"rule": "fact.negation-added", "values": strong_added_negations})
    if soft_added_negations:
        warnings.append({"rule": "fact.negation-soft-added", "values": soft_added_negations})
    if missing_identifiers:
        errors.append({"rule": "fact.identifier-missing", "values": missing_identifiers})
    if added_identifiers:
        warnings.append({"rule": "fact.identifier-added", "values": added_identifiers})
    if missing_entities:
        errors.append({"rule": "fact.entity-missing", "values": missing_entities})
    if added_entities:
        warnings.append({"rule": "fact.entity-added", "values": added_entities})
    return {"source": source_facts, "candidate": candidate_facts, "errors": errors, "warnings": warnings, "pass": not errors}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--format", choices=["text", "json"], default="json")
    args = parser.parse_args()
    result = compare(args.source.read_text(encoding="utf-8"), args.candidate.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("PASS" if result["pass"] else "FAIL")
        for error in result["errors"]:
            print(error["rule"], error.get("values", error))
        for warning in result["warnings"]:
            print("warning", warning["rule"], warning.get("values", warning))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
