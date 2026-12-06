#!/usr/bin/env python3
"""Validate an ablation pre-registration and build its deterministic schedule.

The pre-registration freezes the rubric, arms, repeats, seed, budget, and prune
rule before a paid run. This module never starts a model.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any

TOOLS = Path(__file__).resolve().parent
DEFAULT_PATH = TOOLS.parent / "trace-evals/ablation-preregistration.json"
REPEATS = 3
ARMS = ("A", "B", "C")
SCORECARD_FIELDS = (
    "arm_selection",
    "route_correct",
    "workflow_complete",
    "automated_probe",
    "blind_score",
    "input_tokens",
    "cost_usd",
    "errors",
    "opened_files",
    "leaks",
    "unused_text",
)
CAPABILITIES = (
    "physical_arm_isolation",
    "isolated_home_config",
    "tool_trace_jsonl",
    "leak_audit",
    "hooks_disabled",
    "independent_judge",
)
STATUSES = {"blocked", "ready", "running", "complete"}


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if data.get("status") not in STATUSES:
        errors.append(f"status must be one of {sorted(STATUSES)}")
    if not isinstance(data.get("seed"), int):
        errors.append("seed must be an integer")
    if data.get("repeats") != REPEATS:
        errors.append(f"repeats must be {REPEATS}")

    model = data.get("model")
    if not isinstance(model, dict) or not model.get("candidate"):
        errors.append("model.candidate is required")
    if not isinstance(model, dict) or not model.get("judge"):
        errors.append("model.judge is required")

    arms = data.get("arms")
    if not isinstance(arms, dict) or set(arms) != set(ARMS):
        errors.append(f"arms must be exactly {list(ARMS)}")
    else:
        for name, arm in arms.items():
            if not isinstance(arm, dict) or not arm.get("description"):
                errors.append(f"arm {name} needs a description")
            if "skills" not in arm or "root" not in arm:
                errors.append(f"arm {name} needs skills and root isolation")

    tasks = data.get("tasks")
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 2:
        errors.append("tasks must contain one or two entries")
    else:
        seen: set[str] = set()
        for task in tasks:
            errors.extend(validate_task(task))
            task_id = task.get("id") if isinstance(task, dict) else None
            if task_id in seen:
                errors.append(f"duplicate task id: {task_id}")
            seen.add(task_id)

    prune = data.get("prune_rule")
    if not isinstance(prune, dict):
        errors.append("prune_rule is required")
    else:
        if prune.get("rubric_scale") != [0, 100]:
            errors.append("prune_rule.rubric_scale must be [0, 100]")
        if not isinstance(prune.get("min_median_gain"), (int, float)) or prune.get("min_median_gain", 0) < 0:
            errors.append("prune_rule.min_median_gain must be a non-negative number")
        if prune.get("critical_probe_regression") != "reject":
            errors.append("critical probe regressions must reject the larger text set")
        if prune.get("significance") != "not claimed":
            errors.append("three repeats must not claim statistical significance")

    fields = data.get("scorecard_fields")
    if not isinstance(fields, list):
        errors.append("scorecard_fields must be a list")
    else:
        missing = sorted(set(SCORECARD_FIELDS) - set(fields))
        if missing:
            errors.append(f"scorecard_fields missing: {', '.join(missing)}")

    capabilities = data.get("harness_capabilities")
    if not isinstance(capabilities, dict):
        errors.append("harness_capabilities is required")
    else:
        for name in CAPABILITIES:
            if not isinstance(capabilities.get(name), bool):
                errors.append(f"harness_capabilities.{name} must be a boolean")

    authorization = data.get("authorization")
    if not isinstance(authorization, dict):
        errors.append("authorization is required")
    else:
        if not isinstance(authorization.get("paid_runs"), bool):
            errors.append("authorization.paid_runs must be a boolean")
        budget = authorization.get("budget_usd")
        if not isinstance(budget, (int, float)) or budget < 0:
            errors.append("authorization.budget_usd must be a non-negative number")
    return errors


def validate_task(task: Any) -> list[str]:
    if not isinstance(task, dict):
        return ["each task must be an object"]
    errors: list[str] = []
    for key in ("id", "fixture", "prompt", "provenance"):
        if not task.get(key):
            errors.append(f"task {task.get('id', '?')}: {key} is required")
    rubric = task.get("rubric")
    if not isinstance(rubric, list) or not rubric:
        errors.append(f"task {task.get('id', '?')}: rubric is required")
    else:
        points = 0
        ids: set[str] = set()
        for item in rubric:
            if not isinstance(item, dict):
                errors.append(f"task {task.get('id', '?')}: rubric entries must be objects")
                continue
            if not item.get("id") or not item.get("probe"):
                errors.append(f"task {task.get('id', '?')}: rubric entries need id and probe")
            if item.get("id") in ids:
                errors.append(f"task {task.get('id', '?')}: duplicate rubric id {item.get('id')}")
            ids.add(item.get("id"))
            value = item.get("points")
            if not isinstance(value, int) or value < 0:
                errors.append(f"task {task.get('id', '?')}: rubric points must be non-negative integers")
            else:
                points += value
        if points != 100:
            errors.append(f"task {task.get('id', '?')}: rubric points sum to {points}, not 100")
    if not isinstance(task.get("critical_probes"), list) or not task.get("critical_probes"):
        errors.append(f"task {task.get('id', '?')}: critical_probes are required")
    if not isinstance(task.get("forbidden"), list) or not task.get("forbidden"):
        errors.append(f"task {task.get('id', '?')}: forbidden observations are required")
    return errors


def schedule(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Return arm order per task/repeat, reproducible from the frozen seed."""
    entries: list[dict[str, Any]] = []
    for task in data["tasks"]:
        for repeat in range(1, data["repeats"] + 1):
            rng = random.Random(f"{data['seed']}:{task['id']}:{repeat}")
            order = list(ARMS)
            rng.shuffle(order)
            entries.append(
                {
                    "task": task["id"],
                    "fixture": task["fixture"],
                    "repeat": repeat,
                    "arm_order": order,
                }
            )
    return entries


def gate(data: dict[str, Any]) -> list[str]:
    """Return reasons that block a paid run. An empty list means unblocked."""
    reasons: list[str] = []
    if data.get("status") != "ready":
        reasons.append(f"status is {data.get('status')!r}; only 'ready' may start a paid run")
    authorization = data.get("authorization", {})
    if not authorization.get("paid_runs"):
        reasons.append("paid runs are not authorized")
    if authorization.get("budget_usd", 0) <= 0:
        reasons.append("authorized budget is zero")
    capabilities = data.get("harness_capabilities", {})
    for name in CAPABILITIES:
        if not capabilities.get(name):
            reasons.append(f"harness capability not ready: {name}")
    return reasons


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preregistration", type=Path, default=DEFAULT_PATH)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--schedule", action="store_true")
    parser.add_argument("--gate", action="store_true")
    parser.add_argument("--sha256", action="store_true")
    parser.add_argument("--write-sha256", type=Path)
    args = parser.parse_args()
    if not args.preregistration.is_file():
        print(f"missing pre-registration: {args.preregistration}", file=sys.stderr)
        return 2
    data = load(args.preregistration)
    errors = validate(data)
    if args.check:
        for error in errors:
            print(error, file=sys.stderr)
        if errors:
            return 1
        print("pre-registration valid")
    if args.schedule:
        if errors:
            return 1
        print(json.dumps(schedule(data), ensure_ascii=False, indent=2))
    if args.gate:
        reasons = errors + gate(data)
        for reason in reasons:
            print(reason, file=sys.stderr)
        if reasons:
            return 1
        print("paid run unblocked")
    if args.sha256:
        print(sha256(args.preregistration))
    if args.write_sha256:
        args.write_sha256.write_text(f"{sha256(args.preregistration)}  {args.preregistration.name}\n", encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
