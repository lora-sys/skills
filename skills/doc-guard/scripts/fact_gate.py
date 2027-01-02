#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

MANUAL_REVIEW = "This check compares terms and numbers. Verify roles, permissions and which value belongs to each subject."

NUMBER_RE = re.compile(
    r"(?<![A-Za-z])\d+(?:[.,:/-]\d+)*(?:[ \t]*(?:%|毫秒|秒|分钟|小时|天|"
    r"(?:ms|s|KB|MB|GB|TB|days?|hours?|minutes?|seconds?)(?![A-Za-z])))?", re.IGNORECASE
)
MODAL_RE = re.compile(r"\b(?:must|shall|required|never|always|only|cannot|may not|should not)\b|必须|应当|仅限", re.IGNORECASE)
NEGATION_RE = re.compile(r"\b(?:not|no|never|without|except|unless|cannot)\b|不得(?!不)|禁止|严禁|不能|不可(?!能)|不允许|无需|除非", re.IGNORECASE)
MANDATORY = {"must", "shall", "required", "cannot", "必须", "应当", "仅限"}
STRONG_NEGATIONS = {"not", "no", "never", "cannot", "unless", "不得", "禁止", "严禁", "不能", "不可", "不允许", "无需", "除非"}
IDENTIFIER_RE = re.compile(r"\b(?:[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+|[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+)\b")
ENTITY_STOPWORDS = {
    "the", "this", "that", "these", "those", "it", "if", "in", "on", "at", "for", "from", "to", "and", "or", "but", "not", "no", "yes", "we", "you", "they", "he", "she",
    "agent", "agents", "human", "humans", "user", "users", "source", "candidate", "document", "section", "step", "note", "example", "purpose", "goal", "scope", "decision", "context", "consequences", "limitations", "result", "method", "evidence", "rule", "exceptions", "enforcement", "problem", "goals", "acceptance", "criteria",
}


def entities(text: str) -> list[str]:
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
        "numbers": ["".join(match.group().split()) for match in NUMBER_RE.finditer(text)],
        "modals": [match.group(0).lower() for match in MODAL_RE.finditer(text)],
        "negations": [match.group(0).lower() for match in NEGATION_RE.finditer(text)],
        "identifiers": [match.group(0) for match in IDENTIFIER_RE.finditer(text)],
        "entities": entities(text),
    }


def compare(source: str, candidate: str) -> dict:
    source_facts = facts(source)
    candidate_facts = facts(candidate)
    errors = []
    warnings = []

    for key, name in (("numbers", "number"), ("identifiers", "identifier"), ("entities", "entity")):
        before, after = set(source_facts[key]), set(candidate_facts[key])
        if before - after:
            errors.append({"rule": f"fact.{name}-missing", "values": sorted(before - after)})
        if after - before:
            warnings.append({"rule": f"fact.{name}-added", "values": sorted(after - before)})

    shared = set(source_facts["numbers"]) & set(candidate_facts["numbers"])
    source_order = list(dict.fromkeys(value for value in source_facts["numbers"] if value in shared))
    candidate_order = list(dict.fromkeys(value for value in candidate_facts["numbers"] if value in shared))
    if source_order != candidate_order:
        errors.append({"rule": "fact.number-order", "source": source_order, "candidate": candidate_order})

    for key, name in (("modals", "modality"), ("negations", "negation")):
        original, revised = Counter(source_facts[key]), Counter(candidate_facts[key])
        if missing := original - revised:
            errors.append({"rule": f"fact.{name}-missing", "values": sorted(missing.elements())})
        added = revised - original
        if key == "modals":
            strengthened = sorted(value for value in added.elements() if value in MANDATORY)
            if strengthened:
                errors.append({"rule": "fact.modality-strengthened", "values": strengthened})
        else:
            if strong := added.keys() & STRONG_NEGATIONS:
                errors.append({"rule": "fact.negation-added", "values": sorted(strong)})
            if soft := added.keys() - STRONG_NEGATIONS:
                warnings.append({"rule": "fact.negation-soft-added", "values": sorted(soft)})
    return {"source": source_facts, "candidate": candidate_facts, "errors": errors, "warnings": warnings, "pass": not errors}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--format", choices=["text", "json"], default="json")
    args = parser.parse_args()
    result = compare(args.source.read_text(encoding="utf-8"), args.candidate.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({**result, "manual_review": MANUAL_REVIEW}, ensure_ascii=False, indent=2))
    else:
        print("PASS" if result["pass"] else "FAIL", MANUAL_REVIEW)
        for error in result["errors"]:
            print(error["rule"], error.get("values", error))
        for warning in result["warnings"]:
            print("warning", warning["rule"], warning.get("values", warning))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
