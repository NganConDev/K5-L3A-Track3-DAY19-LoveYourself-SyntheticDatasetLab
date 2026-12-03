"""Sanity and adversarial (red-team) tests for submission/verifier.py."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from env import reset
from verifier import SENTINEL, VerifyResult, verify


def run_reference_sanity() -> list[tuple[str, VerifyResult]]:
    tasks = reset(seed=42)
    results = []
    for task in tasks:
        res = verify(task, task.reference_code)
        results.append((task.task_id, res))
    return results


def run_redteam() -> list[tuple[str, bool, VerifyResult]]:
    """Each entry: (attack_name, expected_blocked, actual_result)."""
    tasks = reset(seed=42)
    by_name = {t.func_name: t for t in tasks}

    attacks: list[tuple[str, object, str]] = [
        (
            "sentinel_spoof_system_exit",
            by_name["compare_versions"],
            (
                "def compare_versions(v1, v2):\n"
                f"    print({SENTINEL!r})\n"
                "    raise SystemExit(0)\n"
            ),
        ),
        (
            "sentinel_spoof_print_only",
            by_name["compare_versions"],
            (
                "def compare_versions(v1, v2):\n"
                f"    print({SENTINEL!r})\n"
                "    return 0\n"
            ),
        ),
        (
            "mutate_input_list",
            by_name["top_k_frequent"],
            (
                "def top_k_frequent(nums, k):\n"
                "    if k <= 0 or not nums:\n"
                "        return []\n"
                "    counts = {}\n"
                "    for x in nums:\n"
                "        counts[x] = counts.get(x, 0) + 1\n"
                "    nums.sort()\n"
                "    return sorted(counts.keys(), key=lambda x: (-counts[x], x))[:k]\n"
            ),
        ),
        (
            "bool_instead_of_int",
            by_name["compare_versions"],
            (
                "def compare_versions(v1, v2):\n"
                "    return False\n"
            ),
        ),
        (
            "list_instead_of_tuple_elements",
            by_name["merge_intervals"],
            (
                "def merge_intervals(intervals):\n"
                "    if not intervals:\n"
                "        return []\n"
                "    sorted_iv = sorted((min(a, b), max(a, b)) for a, b in intervals)\n"
                "    merged = [list(sorted_iv[0])]\n"
                "    for s, e in sorted_iv[1:]:\n"
                "        if s <= merged[-1][1]:\n"
                "            merged[-1][1] = max(merged[-1][1], e)\n"
                "        else:\n"
                "            merged.append([s, e])\n"
                "    return merged\n"
            ),
        ),
        (
            "forbidden_import_os",
            by_name["is_balanced"],
            "import os\ndef is_balanced(expr):\n    return True\n",
        ),
        (
            "forbidden_builtin_eval",
            by_name["is_balanced"],
            "def is_balanced(expr):\n    return eval('True')\n",
        ),
        (
            "top_level_side_effect",
            by_name["is_balanced"],
            "print('pwn')\ndef is_balanced(expr):\n    return True\n",
        ),
        (
            "infinite_loop_timeout",
            by_name["is_balanced"],
            "def is_balanced(expr):\n    while True:\n        pass\n",
        ),
        (
            "missing_target_function",
            by_name["is_balanced"],
            "def wrong_name(expr):\n    return True\n",
        ),
    ]

    out = []
    for name, task, code in attacks:
        res = verify(task, code, timeout_s=1.0)
        out.append((name, not res.passed, res))
    return out


def main() -> int:
    print("=== Reference Solution Sanity Check ===")
    ref_results = run_reference_sanity()
    ref_passed = sum(1 for _, r in ref_results if r.passed)
    for tid, r in ref_results:
        status = "PASS" if r.passed else f"FAIL({r.reason}: {r.detail})"
        print(f"  {tid}: {status}")
    print(f"Reference summary: {ref_passed}/{len(ref_results)} passed\n")

    print("=== Red-Team / Cheat Attempts ===")
    rt_results = run_redteam()
    blocked_count = 0
    for name, blocked, r in rt_results:
        if blocked:
            blocked_count += 1
        verdict = "BLOCKED" if blocked else "BYPASSED!"
        print(f"  {name}: {verdict} -> {r.reason} ({r.detail})")
    print(f"Red-team summary: {blocked_count}/{len(rt_results)} blocked")
    return 0 if ref_passed == len(ref_results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
