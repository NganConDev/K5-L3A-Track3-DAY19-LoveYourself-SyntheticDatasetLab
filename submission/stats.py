"""Reproducible metrics calculator for LAB 19 datasets."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def compute_stats(accepted_path: Path, rejected_path: Path) -> dict:
    accepted = load_jsonl(accepted_path)
    rejected = load_jsonl(rejected_path)
    all_rows = accepted + rejected

    total = len(all_rows)
    n_acc = len(accepted)
    n_rej = len(rejected)

    reason_counts = Counter(r.get("reason", "UNKNOWN") for r in rejected)
    per_task: dict[str, dict[str, int]] = defaultdict(lambda: {"pass": 0, "fail": 0})
    for r in accepted:
        per_task[r["task_id"]]["pass"] += 1
    for r in rejected:
        per_task[r["task_id"]]["fail"] += 1

    mixed_tasks = 0
    always_pass = 0
    always_fail = 0
    for counts in per_task.values():
        p, f = counts["pass"], counts["fail"]
        if p > 0 and f > 0:
            mixed_tasks += 1
        elif p > 0:
            always_pass += 1
        else:
            always_fail += 1

    return {
        "total_rollouts": total,
        "accepted": n_acc,
        "rejected": n_rej,
        "pass_rate": (n_acc / total) if total else 0.0,
        "num_tasks": len(per_task),
        "mixed_tasks": mixed_tasks,
        "always_pass_tasks": always_pass,
        "always_fail_tasks": always_fail,
        "rejection_reasons": dict(reason_counts.most_common()),
        "per_task": dict(sorted(per_task.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute LAB 19 dataset statistics.")
    base = Path(__file__).resolve().parent
    parser.add_argument("--accepted", type=Path, default=base / "dataset_accepted.jsonl")
    parser.add_argument("--rejected", type=Path, default=base / "dataset_rejected.jsonl")
    args = parser.parse_args()

    s = compute_stats(args.accepted, args.rejected)
    print(f"Total rollouts : {s['total_rollouts']}")
    print(f"Accepted (PASS): {s['accepted']} ({s['pass_rate']:.1%})")
    print(f"Rejected (FAIL): {s['rejected']}")
    print(
        f"Tasks          : {s['num_tasks']} total "
        f"(mixed PASS+FAIL: {s['mixed_tasks']}, always PASS: {s['always_pass_tasks']}, always FAIL: {s['always_fail_tasks']})"
    )
    if s["rejection_reasons"]:
        print("Rejection reasons:")
        for reason, cnt in s["rejection_reasons"].items():
            print(f"  - {reason}: {cnt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
