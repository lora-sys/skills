#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "trace-evals" / "ai-tone" / "corpus.json"


def stratified_sample(corpus: dict[str, Any], size: int, seed: int) -> tuple[list[dict[str, Any]], dict[str, str]]:
    rng = random.Random(seed)
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for case in corpus["cases"]:
        groups.setdefault((case["profile"], case["language"], case["kind"]), []).append(case)
    for cases in groups.values():
        rng.shuffle(cases)
    selected: list[dict[str, Any]] = []
    keys = sorted(groups)
    while len(selected) < size and any(groups[key] for key in keys):
        for key in keys:
            if groups[key] and len(selected) < size:
                selected.append(groups[key].pop())
    rng.shuffle(selected)
    blind: list[dict[str, Any]] = []
    mapping: dict[str, str] = {}
    for index, case in enumerate(selected, 1):
        sample_id = f"sample-{index:04d}"
        mapping[sample_id] = case["id"]
        blind.append({"id": sample_id, "profile": case["profile"], "language": case["language"], "text": case["text"]})
    return blind, mapping


def cohen_kappa(left: list[str], right: list[str]) -> float:
    if not left:
        return 0.0
    categories = sorted(set(left + right))
    observed = sum(a == b for a, b in zip(left, right)) / len(left)
    left_counts = Counter(left)
    right_counts = Counter(right)
    expected = sum((left_counts[category] / len(left)) * (right_counts[category] / len(right)) for category in categories)
    return round((observed - expected) / (1 - expected), 4) if expected != 1 else 1.0


def load_labels(path: Path) -> dict[str, dict[str, Any]]:
    labels: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        if item["id"] in labels:
            raise ValueError(f"duplicate label id: {item['id']}")
        if item["label"] not in {"defect", "clean", "uncertain"}:
            raise ValueError(f"invalid label for {item['id']}: {item['label']}")
        labels[item["id"]] = item
    return labels


def agreement(left: dict[str, dict[str, Any]], right: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if set(left) != set(right):
        missing = sorted(set(left) - set(right))
        unexpected = sorted(set(right) - set(left))
        raise ValueError(f"reviewer ID sets differ: missing={missing}, unexpected={unexpected}")
    ids = sorted(left)
    left_labels = [left[item]["label"] for item in ids]
    right_labels = [right[item]["label"] for item in ids]
    binary_left = ["defect" if label == "defect" else "non-defect" for label in left_labels]
    binary_right = ["defect" if label == "defect" else "non-defect" for label in right_labels]
    return {
        "paired_cases": len(ids),
        "exact_agreement": round(sum(a == b for a, b in zip(left_labels, right_labels)) / len(ids), 4) if ids else 0.0,
        "three_class_kappa": cohen_kappa(left_labels, right_labels),
        "binary_agreement": round(sum(a == b for a, b in zip(binary_left, binary_right)) / len(ids), 4) if ids else 0.0,
        "binary_kappa": cohen_kappa(binary_left, binary_right),
        "left_defect_rate": round(left_labels.count("defect") / len(ids), 4) if ids else 0.0,
        "right_defect_rate": round(right_labels.count("defect") / len(ids), 4) if ids else 0.0,
        "confusion": {
            f"{a}->{b}": count
            for (a, b), count in sorted(Counter(zip(left_labels, right_labels)).items())
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Create blind AI-tone samples or compare two independent label files")
    subparsers = parser.add_subparsers(dest="command", required=True)
    sample = subparsers.add_parser("sample")
    sample.add_argument("--corpus", type=Path, default=CORPUS)
    sample.add_argument("--output", type=Path, required=True)
    sample.add_argument("--size", type=int, default=60)
    sample.add_argument("--seed", type=int, default=42)
    compare = subparsers.add_parser("compare")
    compare.add_argument("--left", type=Path, required=True)
    compare.add_argument("--right", type=Path, required=True)
    compare.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "sample":
        corpus = json.loads(args.corpus.read_text(encoding="utf-8"))
        cases, mapping = stratified_sample(corpus, args.size, args.seed)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8") as handle:
            for case in cases:
                handle.write(json.dumps(case, ensure_ascii=False) + "\n")
        mapping_path = args.output.with_suffix(".mapping.json")
        mapping_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {len(cases)} blind cases to {args.output}; source mapping kept separately at {mapping_path}")
        return 0
    try:
        report = agreement(load_labels(args.left), load_labels(args.right))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
