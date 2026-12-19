#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "skills" / "doc-guard" / "scripts" / "prose_lint.mjs"
CORPUS = ROOT / "trace-evals" / "ai-tone" / "corpus.json"
GUARD_SPEC = importlib.util.spec_from_file_location("doc_guard_benchmark", ROOT / "skills" / "doc-guard" / "scripts" / "check.py")
assert GUARD_SPEC and GUARD_SPEC.loader
guard = importlib.util.module_from_spec(GUARD_SPEC)
sys.modules[GUARD_SPEC.name] = guard
GUARD_SPEC.loader.exec_module(guard)


def run_case(case: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "profile": case["profile"],
        "items": [{"id": case["id"], "text": case["text"], "lint_text": guard.markdown_prose(case["text"])}],
        "allowed_terms": case.get("allowed_terms", []),
        "autofix": case.get("kind") == "preservation",
    }
    completed = subprocess.run(
        ["node", str(ENGINE)],
        input=json.dumps(payload, ensure_ascii=False),
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"{case['id']}: prose engine failed: {completed.stderr.strip()}")
    return json.loads(completed.stdout)[0]


def wilson_interval(successes: int, total: int) -> list[float]:
    if total == 0:
        return [1.0, 1.0]
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / denominator
    return [round(max(0.0, center - margin), 4), round(min(1.0, center + margin), 4)]


def preserved(result: dict[str, Any], case: dict[str, Any]) -> bool:
    fixed = result.get("fixed_text")
    if fixed is None:
        return False
    critical = case.get("critical", {})
    for token in critical.get("numbers", []) + critical.get("code", []) + critical.get("urls", []) + critical.get("tokens", []):
        if token not in fixed:
            return False
    for pattern, label in (
        (r"`[^`]+`", "code spans"),
        (r"https?://[^\s)]+", "URLs"),
        (r"\[\[\d+\]\]", "citations"),
        (r"\b(?:not|never|no|must|should|cannot|can't|won't|don't|doesn't|isn't|aren't|might|could|may)\b", "negation and modality"),
        (r"不得|不能|不可|没有|未|必须|应当|应该|可以|禁止|允许", "negation and modality"),
    ):
        if re.findall(pattern, case["text"], flags=re.IGNORECASE) != re.findall(pattern, fixed, flags=re.IGNORECASE):
            return False
    return True


def run_rule_smoke() -> dict[str, Any]:
    pack_dir = ROOT / "skills" / "doc-guard" / "assets" / "ai-style"
    profiles = json.loads((pack_dir / "profiles.json").read_text(encoding="utf-8"))["profiles"]
    positives = 0
    negatives = 0
    total = 0
    failures: list[str] = []
    for language in ("en", "zh"):
        pack = json.loads((pack_dir / f"{language}.json").read_text(encoding="utf-8"))
        local = json.loads((pack_dir / f"local-{language}.json").read_text(encoding="utf-8"))
        for rule in [*pack["rules"], *local["rules"]]:
            if rule.get("detect", {}).get("type") != "regex" or not rule.get("before"):
                continue
            candidates = [
                name
                for name, profile in profiles.items()
                if rule["id"] not in profile.get("disabled_rules", [])
            ]
            profile = max(candidates, key=lambda name: rule.get("purpose_weights", {}).get(profiles[name].get("purpose"), 0))
            total += 1
            before = run_case({"id": f"smoke-{rule['id']}-before", "profile": profile, "text": rule["before"]})
            if any(issue["rule"] == rule["id"] for issue in before["issues"]):
                positives += 1
            else:
                failures.append(f"{rule['id']}: before example did not match")
            if rule.get("after"):
                after = run_case({"id": f"smoke-{rule['id']}-after", "profile": profile, "text": rule["after"]})
                if not any(issue["rule"] == rule["id"] for issue in after["issues"]):
                    negatives += 1
                else:
                    failures.append(f"{rule['id']}: after example still matched")
    return {
        "rules": total,
        "positive_pass": positives,
        "negative_pass": negatives,
        "pass_rate": round((positives + negatives) / (total * 2), 4) if total else 1.0,
        "failures": failures,
    }


def score_labeled_case(case: dict[str, Any], issues: list[dict[str, Any]]) -> dict[str, Any]:
    expected = set(case["expected"])
    actual = {issue["rule"] for issue in issues}
    matched_indexes: set[int] = set()
    span_total = 0
    span_exact_hits = 0
    span_overlap_hits = 0
    for rule, span_value in case.get("expected_spans", {}).items():
        spans = [span_value] if isinstance(span_value, str) else span_value
        for span in spans:
            span_total += 1
            candidates = [
                index
                for index, issue in enumerate(issues)
                if index not in matched_indexes
                and issue["rule"] == rule
                and (span in issue.get("text", "") or issue.get("text", "") in span)
            ]
            exact = next((index for index in candidates if issues[index].get("text", "") == span), None)
            chosen = exact if exact is not None else candidates[0] if candidates else None
            if chosen is not None:
                matched_indexes.add(chosen)
                span_overlap_hits += 1
                span_exact_hits += exact is not None
    return {
        "seeded_hit": int(bool(expected & actual)),
        "expected_hits": len(expected & actual),
        "expected_total": len(expected),
        "true_positive_flags": len(matched_indexes),
        "false_positive_flags": len(issues) - len(matched_indexes),
        "span_total": span_total,
        "span_exact_hits": span_exact_hits,
        "span_overlap_hits": span_overlap_hits,
        "actual": actual,
    }


def aggregate_metrics(cases: list[dict[str, Any]], results: list[dict[str, Any]]) -> dict[str, Any]:
    result_by_id = {result["id"]: result for result in results}
    seeded = [case for case in cases if case["kind"] == "seeded"]
    clean = [case for case in cases if case["kind"] == "clean"]
    preservation = [case for case in cases if case["kind"] == "preservation"]
    totals = {
        "seeded_hits": 0,
        "expected_hits": 0,
        "expected_total": 0,
        "true_positive_flags": 0,
        "false_positive_flags": 0,
        "span_total": 0,
        "span_exact_hits": 0,
        "span_overlap_hits": 0,
    }
    for case in [*seeded, *preservation]:
        scored = score_labeled_case(case, result_by_id[case["id"]]["issues"])
        totals["seeded_hits"] += scored["seeded_hit"] if case["kind"] == "seeded" else 0
        for key in ("expected_hits", "expected_total", "true_positive_flags", "false_positive_flags", "span_total", "span_exact_hits", "span_overlap_hits"):
            totals[key] += scored[key]
    clean_hits = sum(not result_by_id[case["id"]]["issues"] for case in clean)
    totals["false_positive_flags"] += sum(len(result_by_id[case["id"]]["issues"]) for case in clean)
    preservation_hits = sum(preserved(result_by_id[case["id"]], case) for case in preservation)
    flagged = totals["true_positive_flags"] + totals["false_positive_flags"]
    return {
        "cases": len(cases),
        "seeded_cases": len(seeded),
        "clean_controls": len(clean),
        "preservation_cases": len(preservation),
        "seeded_case_recall": round(totals["seeded_hits"] / len(seeded), 4) if seeded else 1.0,
        "expected_rule_recall": round(totals["expected_hits"] / totals["expected_total"], 4) if totals["expected_total"] else 1.0,
        "precision": round(totals["true_positive_flags"] / flagged, 4) if flagged else 1.0,
        "span_exact_recall": round(totals["span_exact_hits"] / totals["span_total"], 4) if totals["span_total"] else 1.0,
        "span_overlap_recall": round(totals["span_overlap_hits"] / totals["span_total"], 4) if totals["span_total"] else 1.0,
        "clean_pass_rate": round(clean_hits / len(clean), 4) if clean else 1.0,
        "false_positive_rate": round((len(clean) - clean_hits) / len(clean), 4) if clean else 0.0,
        "preservation_pass_rate": round(preservation_hits / len(preservation), 4) if preservation else 1.0,
        "seeded_recall_95_wilson": wilson_interval(totals["seeded_hits"], len(seeded)),
        "clean_pass_95_wilson": wilson_interval(clean_hits, len(clean)),
        "precision_95_wilson": wilson_interval(totals["true_positive_flags"], flagged),
        "span_overlap_95_wilson": wilson_interval(totals["span_overlap_hits"], totals["span_total"]),
    }


def evaluate(corpus: dict[str, Any], verbose: bool = False, breakdown: bool = False) -> tuple[dict[str, Any], bool]:
    cases = corpus["cases"]
    results = [run_case(case) for case in cases]
    result_by_id = {result["id"]: result for result in results}

    seeded = [case for case in cases if case["kind"] == "seeded"]
    clean = [case for case in cases if case["kind"] == "clean"]
    preservation = [case for case in cases if case["kind"] == "preservation"]

    if verbose:
        for case in seeded:
            scored = score_labeled_case(case, result_by_id[case["id"]]["issues"])
            if not set(case["expected"]) <= scored["actual"]:
                print(f"MISS {case['id']}: expected {sorted(set(case['expected']))}, actual {sorted(scored['actual'])}")

    metrics = aggregate_metrics(cases, results)
    thresholds = corpus["thresholds"]
    rule_smoke = run_rule_smoke()
    passed = all([
        metrics["seeded_case_recall"] >= thresholds["seeded_case_recall"],
        metrics["expected_rule_recall"] >= thresholds["expected_rule_recall"],
        metrics["precision"] >= thresholds["min_precision"],
        metrics["span_overlap_recall"] >= thresholds["min_span_overlap_recall"],
        metrics["clean_pass_rate"] >= thresholds["clean_pass_rate"],
        metrics["false_positive_rate"] <= thresholds["max_false_positive_rate"],
        metrics["preservation_pass_rate"] >= thresholds["preservation_pass_rate"],
        rule_smoke["pass_rate"] >= thresholds["rule_smoke_pass_rate"],
    ])
    report: dict[str, Any] = {"metrics": metrics, "thresholds": thresholds, "rule_smoke": rule_smoke, "passed": passed}
    if breakdown:
        report["breakdown"] = {}
        for key in ("profile", "language"):
            groups: dict[str, list[dict[str, Any]]] = {}
            for case in cases:
                groups.setdefault(case[key], []).append(case)
            report["breakdown"][key] = {
                name: aggregate_metrics(group, [result_by_id[case["id"]] for case in group])
                for name, group in sorted(groups.items())
            }
    if verbose:
        for failure in rule_smoke["failures"]:
            print(f"RULE SMOKE FAIL {failure}")
        for case in clean:
            issues = result_by_id[case["id"]]["issues"]
            if issues:
                print(f"FALSE POSITIVE {case['id']}: {sorted({issue['rule'] for issue in issues})}")
        for case in preservation:
            if not preserved(result_by_id[case["id"]], case):
                print(f"PRESERVATION FAIL {case['id']}: {result_by_id[case['id']].get('fixed_text')}")
    return report, passed


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate scenario-aware AI-tone rules on the curated corpus")
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--breakdown", action="store_true", help="Include per-profile and per-language metrics")
    parser.add_argument("--output", type=Path, help="Write the JSON report to a file")
    args = parser.parse_args()
    corpus = json.loads(args.corpus.read_text(encoding="utf-8"))
    report, passed = evaluate(corpus, args.verbose, args.breakdown)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    if args.format == "json":
        print(rendered, end="")
    else:
        for name, value in report["metrics"].items():
            print(f"{name}: {value}")
        print(f"rule_smoke: {report['rule_smoke']['pass_rate']} ({report['rule_smoke']['positive_pass']} positive, {report['rule_smoke']['negative_pass']} negative)")
        if args.breakdown:
            for dimension, groups in report["breakdown"].items():
                for name, metrics in groups.items():
                    print(f"{dimension}/{name}: cases={metrics['cases']} recall={metrics['seeded_case_recall']} precision={metrics['precision']} clean={metrics['clean_pass_rate']} preservation={metrics['preservation_pass_rate']}")
        print(f"thresholds: {json.dumps(report['thresholds'], sort_keys=True)}")
        print(f"result: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
