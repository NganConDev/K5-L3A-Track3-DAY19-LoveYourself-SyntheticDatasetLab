"""Environment for unit-tested Python function synthesis (LAB 19).

Provides:
- reset(seed): deterministic task generation with prompt, hidden tests, and reference solution
- actions: Python function code string
- step(action): evaluates candidate code against the verifier
"""

from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Any, Callable


@dataclass
class Task:
    task_id: str
    seed: int
    func_name: str
    signature: str
    category: str
    difficulty: str
    prompt: str
    reference_code: str
    # Each test case is (args_tuple, kwargs_dict, expected_value)
    # or a check_fn_source that validates candidate(func) against reference.
    test_cases: list[tuple[tuple[Any, ...], dict[str, Any], Any]] = field(default_factory=list)
    check_non_mutation: bool = False


def _make_tasks(seed: int) -> list[Task]:
    rng = random.Random(seed)
    tasks: list[Task] = []

    # 1. Merge overlapping intervals (with custom tie/touching rule)
    touch_merge = rng.choice([True, False])
    rule_desc = (
        "Intervals that touch at endpoints (e.g. [1, 3] and [3, 5]) MUST be merged."
        if touch_merge
        else "Intervals that only touch at endpoints (e.g. [1, 3] and [3, 5]) MUST NOT be merged; only strictly overlapping intervals merge."
    )
    ref_merge = (
        f"def merge_intervals(intervals):\n"
        f"    if not intervals:\n"
        f"        return []\n"
        f"    sorted_iv = sorted((min(a, b), max(a, b)) for a, b in intervals)\n"
        f"    merged = [list(sorted_iv[0])]\n"
        f"    for s, e in sorted_iv[1:]:\n"
        f"        if {'s <= merged[-1][1]' if touch_merge else 's < merged[-1][1]'}:\n"
        f"            merged[-1][1] = max(merged[-1][1], e)\n"
        f"        else:\n"
        f"            merged.append([s, e])\n"
        f"    return [tuple(x) for x in merged]\n"
    )
    ns: dict[str, Any] = {}
    exec(ref_merge, ns)
    fn = ns["merge_intervals"]
    cases_1 = [
        ([],),
        ([(1, 3), (3, 5)],),
        ([(5, 1), (2, 4), (10, 12), (11, 15)],),
        ([(-5, -1), (-3, 2), (2, 4), (6, 6)],),
    ]
    for _ in range(6):
        iv = [(rng.randint(-20, 20), rng.randint(-20, 20)) for _ in range(rng.randint(1, 8))]
        cases_1.append((iv,))
    tasks.append(
        Task(
            task_id=f"merge_intervals_s{seed}",
            seed=seed,
            func_name="merge_intervals",
            signature="def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:",
            category="intervals",
            difficulty="medium",
            prompt=(
                "Write a Python function `merge_intervals(intervals)` that takes a list of `(start, end)` integer pairs "
                "(note: a pair may have `start > end`, so normalize each pair to `(min, max)` first) and returns a sorted "
                f"list of merged `(start, end)` tuples. {rule_desc} Do not mutate the input list."
            ),
            reference_code=ref_merge,
            test_cases=[((c,), {}, fn(c)) for (c,) in cases_1],
            check_non_mutation=True,
        )
    )

    # 2. Run-length encoding with escape or threshold
    min_run = rng.choice([2, 3])
    ref_rle = (
        f"def compress_runs(text):\n"
        f"    if not text:\n"
        f"        return ''\n"
        f"    out = []\n"
        f"    i = 0\n"
        f"    n = len(text)\n"
        f"    while i < n:\n"
        f"        j = i + 1\n"
        f"        while j < n and text[j] == text[i]:\n"
        f"            j += 1\n"
        f"        count = j - i\n"
        f"        if count >= {min_run}:\n"
        f"            out.append(f'{{text[i]}}{{count}}')\n"
        f"        else:\n"
        f"            out.append(text[i:j])\n"
        f"        i = j\n"
        f"    return ''.join(out)\n"
    )
    ns = {}
    exec(ref_rle, ns)
    fn = ns["compress_runs"]
    cases_2 = ["", "a", "aa", "aaa", "abbbccdddd", "wwwwaaadexxxxxx"]
    for _ in range(6):
        s = "".join(rng.choice("abcd") * rng.randint(1, 4) for _ in range(rng.randint(1, 6)))
        cases_2.append(s)
    tasks.append(
        Task(
            task_id=f"compress_runs_s{seed}",
            seed=seed,
            func_name="compress_runs",
            signature="def compress_runs(text: str) -> str:",
            category="strings",
            difficulty="medium",
            prompt=(
                "Write a Python function `compress_runs(text)` that performs run-length encoding on `text`, "
                f"EXCEPT runs shorter than {min_run} characters must be kept as-is (e.g., if threshold is {min_run}, "
                f"a run of length {min_run} becomes `<char>{min_run}`, while a run of length {min_run - 1} stays as the raw characters)."
            ),
            reference_code=ref_rle,
            test_cases=[((c,), {}, fn(c)) for c in cases_2],
        )
    )

    # 3. Top-k frequent elements with deterministic tie-breaking
    ref_topk = (
        "def top_k_frequent(nums, k):\n"
        "    if k <= 0 or not nums:\n"
        "        return []\n"
        "    counts = {}\n"
        "    for x in nums:\n"
        "        counts[x] = counts.get(x, 0) + 1\n"
        "    ordered = sorted(counts.keys(), key=lambda x: (-counts[x], x))\n"
        "    return ordered[:k]\n"
    )
    ns = {}
    exec(ref_topk, ns)
    fn = ns["top_k_frequent"]
    cases_3 = [
        ([], 3),
        ([1, 2, 3], 0),
        ([4, 4, 1, 1, 2, 2, 3], 2),
        ([-1, -1, -2, -2, 0], 2),
        ([5, 5, 5], 10),
    ]
    for _ in range(6):
        arr = [rng.randint(-5, 5) for _ in range(rng.randint(3, 15))]
        k = rng.randint(1, 5)
        cases_3.append((arr, k))
    tasks.append(
        Task(
            task_id=f"top_k_frequent_s{seed}",
            seed=seed,
            func_name="top_k_frequent",
            signature="def top_k_frequent(nums: list[int], k: int) -> list[int]:",
            category="counting",
            difficulty="easy-medium",
            prompt=(
                "Write a Python function `top_k_frequent(nums, k)` that returns the `k` most frequent integers in `nums`, "
                "sorted by descending frequency. Break ties by smaller integer value first. "
                "If `k <= 0` or `nums` is empty, return `[]`. If `k` exceeds unique elements, return all unique elements in that order."
            ),
            reference_code=ref_topk,
            test_cases=[(c, {}, fn(*c)) for c in cases_3],
            check_non_mutation=True,
        )
    )

    # 4. Balanced brackets with multiple types + ignore non-bracket chars
    ref_bal = (
        "def is_balanced(expr):\n"
        "    pairs = {')': '(', ']': '[', '}': '{'}\n"
        "    opens = set(pairs.values())\n"
        "    stack = []\n"
        "    for ch in expr:\n"
        "        if ch in opens:\n"
        "            stack.append(ch)\n"
        "        elif ch in pairs:\n"
        "            if not stack or stack[-1] != pairs[ch]:\n"
        "                return False\n"
        "            stack.pop()\n"
        "    return len(stack) == 0\n"
    )
    ns = {}
    exec(ref_bal, ns)
    fn = ns["is_balanced"]
    cases_4 = ["", "abc", "([a+b]*{c-d})", "([)]", "(((", "())", "{[()()]}", "]["]
    for _ in range(6):
        s = "".join(rng.choice("()[]{}ab+1 ") for _ in range(rng.randint(2, 12)))
        cases_4.append(s)
    tasks.append(
        Task(
            task_id=f"is_balanced_s{seed}",
            seed=seed,
            func_name="is_balanced",
            signature="def is_balanced(expr: str) -> bool:",
            category="stacks",
            difficulty="easy-medium",
            prompt=(
                "Write a Python function `is_balanced(expr)` that returns `True` if all `()`, `[]`, and `{}` brackets in `expr` "
                "are properly balanced and nested, and `False` otherwise. Ignore all non-bracket characters."
            ),
            reference_code=ref_bal,
            test_cases=[((c,), {}, fn(c)) for c in cases_4],
        )
    )

    # 5. Evaluate Reverse Polish Notation (with integer division truncating toward zero)
    ref_rpn = (
        "def eval_rpn(tokens):\n"
        "    stack = []\n"
        "    for t in tokens:\n"
        "        if t in ('+', '-', '*', '/'):\n"
        "            b = stack.pop()\n"
        "            a = stack.pop()\n"
        "            if t == '+':\n"
        "                stack.append(a + b)\n"
        "            elif t == '-':\n"
        "                stack.append(a - b)\n"
        "            elif t == '*':\n"
        "                stack.append(a * b)\n"
        "            else:\n"
        "                stack.append(int(a / b))\n"
        "        else:\n"
        "            stack.append(int(t))\n"
        "    return stack[0] if stack else 0\n"
    )
    ns = {}
    exec(ref_rpn, ns)
    fn = ns["eval_rpn"]
    cases_5 = [
        (["2", "1", "+", "3", "*"],),
        (["4", "13", "5", "/", "+"],),
        (["-7", "3", "/"],),  # -2, NOT -3!
        (["10", "6", "9", "3", "+", "-11", "*", "/", "*", "17", "+", "5", "+"],),
        ([],),
        (["-42"],),
    ]
    tasks.append(
        Task(
            task_id=f"eval_rpn_s{seed}",
            seed=seed,
            func_name="eval_rpn",
            signature="def eval_rpn(tokens: list[str]) -> int:",
            category="stacks",
            difficulty="medium",
            prompt=(
                "Write a Python function `eval_rpn(tokens)` that evaluates an arithmetic expression in Reverse Polish Notation. "
                "Valid operators are `+`, `-`, `*`, `/`. Division between two integers MUST truncate toward zero "
                "(e.g., `-7 / 3 -> -2`, not `-3`). If `tokens` is empty, return `0`. Do not mutate `tokens`."
            ),
            reference_code=ref_rpn,
            test_cases=[(c, {}, fn(*c)) for c in cases_5],
            check_non_mutation=True,
        )
    )

    # 6. Longest subarray with sum <= target (positive integers? No, allow zeros, positive ints)
    ref_sub = (
        "def longest_subarray_at_most(nums, target):\n"
        "    left = 0\n"
        "    cur = 0\n"
        "    best = 0\n"
        "    for right, val in enumerate(nums):\n"
        "        cur += val\n"
        "        while left <= right and cur > target:\n"
        "            cur -= nums[left]\n"
        "            left += 1\n"
        "        best = max(best, right - left + 1)\n"
        "    return best\n"
    )
    ns = {}
    exec(ref_sub, ns)
    fn = ns["longest_subarray_at_most"]
    cases_6 = [
        ([], 5),
        ([1, 2, 3], 0),
        ([0, 0, 0], 0),
        ([3, 1, 2, 1, 1, 1, 5], 4),
        ([10, 20, 30], 5),
    ]
    for _ in range(6):
        arr = [rng.randint(0, 6) for _ in range(rng.randint(3, 14))]
        tgt = rng.randint(0, 12)
        cases_6.append((arr, tgt))
    tasks.append(
        Task(
            task_id=f"longest_subarray_at_most_s{seed}",
            seed=seed,
            func_name="longest_subarray_at_most",
            signature="def longest_subarray_at_most(nums: list[int], target: int) -> int:",
            category="sliding_window",
            difficulty="medium",
            prompt=(
                "Write a Python function `longest_subarray_at_most(nums, target)` where `nums` contains non-negative integers "
                "and `target >= 0`. Return the length of the longest contiguous subarray whose sum is `<= target`."
            ),
            reference_code=ref_sub,
            test_cases=[(c, {}, fn(*c)) for c in cases_6],
            check_non_mutation=True,
        )
    )

    # 7. Group anagrams with canonical key and sorted output
    ref_ana = (
        "def group_anagrams(words):\n"
        "    groups = {}\n"
        "    for w in words:\n"
        "        key = ''.join(sorted(w.lower()))\n"
        "        groups.setdefault(key, []).append(w)\n"
        "    res = [sorted(g) for g in groups.values()]\n"
        "    res.sort(key=lambda g: (-len(g), g[0]))\n"
        "    return res\n"
    )
    ns = {}
    exec(ref_ana, ns)
    fn = ns["group_anagrams"]
    cases_7 = [
        ([],),
        (["eat", "tea", "tan", "ate", "nat", "bat"],),
        (["Listen", "Silent", "enlist", "hello"],),
        (["a", "a", "b"],),
    ]
    tasks.append(
        Task(
            task_id=f"group_anagrams_s{seed}",
            seed=seed,
            func_name="group_anagrams",
            signature="def group_anagrams(words: list[str]) -> list[list[str]]:",
            category="hashing",
            difficulty="medium",
            prompt=(
                "Write a Python function `group_anagrams(words)` that groups case-insensitive anagrams together. "
                "Each group must be sorted lexicographically (standard Python string sort). "
                "Sort the list of groups by descending group size, breaking ties by the first word in each group ascending."
            ),
            reference_code=ref_ana,
            test_cases=[(c, {}, fn(*c)) for c in cases_7],
            check_non_mutation=True,
        )
    )

    # 8. Matrix spiral traversal
    ref_spiral = (
        "def spiral_order(matrix):\n"
        "    if not matrix or not matrix[0]:\n"
        "        return []\n"
        "    res = []\n"
        "    top, bottom = 0, len(matrix) - 1\n"
        "    left, right = 0, len(matrix[0]) - 1\n"
        "    while top <= bottom and left <= right:\n"
        "        for c in range(left, right + 1):\n"
        "            res.append(matrix[top][c])\n"
        "        top += 1\n"
        "        for r in range(top, bottom + 1):\n"
        "            res.append(matrix[r][right])\n"
        "        right -= 1\n"
        "        if top <= bottom:\n"
        "            for c in range(right, left - 1, -1):\n"
        "                res.append(matrix[bottom][c])\n"
        "            bottom -= 1\n"
        "        if left <= right:\n"
        "            for r in range(bottom, top - 1, -1):\n"
        "                res.append(matrix[r][left])\n"
        "            left += 1\n"
        "    return res\n"
    )
    ns = {}
    exec(ref_spiral, ns)
    fn = ns["spiral_order"]
    cases_8 = [
        ([],),
        ([[]],),
        ([[42]],),
        ([[1, 2, 3, 4]],),
        ([[1], [2], [3]],),
        ([[1, 2, 3], [4, 5, 6], [7, 8, 9]],),
        ([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]],),
    ]
    tasks.append(
        Task(
            task_id=f"spiral_order_s{seed}",
            seed=seed,
            func_name="spiral_order",
            signature="def spiral_order(matrix: list[list[int]]) -> list[int]:",
            category="matrix",
            difficulty="medium",
            prompt=(
                "Write a Python function `spiral_order(matrix)` that returns all elements of a 2D rectangular `matrix` "
                "in clockwise spiral order starting from top-left. Handle empty matrices (`[]` or `[[]]`), single rows, and single columns."
            ),
            reference_code=ref_spiral,
            test_cases=[(c, {}, fn(*c)) for c in cases_8],
            check_non_mutation=True,
        )
    )

    # 9. Minimum meeting rooms required (sweep line)
    ref_rooms = (
        "def min_meeting_rooms(intervals):\n"
        "    if not intervals:\n"
        "        return 0\n"
        "    events = []\n"
        "    for s, e in intervals:\n"
        "        if s < e:\n"
        "            events.append((s, 1))\n"
        "            events.append((e, -1))\n"
        "    events.sort(key=lambda x: (x[0], x[1]))\n"
        "    cur = 0\n"
        "    best = 0\n"
        "    for _, delta in events:\n"
        "        cur += delta\n"
        "        if cur > best:\n"
        "            best = cur\n"
        "    return best\n"
    )
    ns = {}
    exec(ref_rooms, ns)
    fn = ns["min_meeting_rooms"]
    cases_9 = [
        ([],),
        ([(0, 10), (10, 20)],),  # touching -> 1 room
        ([(0, 30), (5, 10), (15, 20)],),
        ([(1, 5), (2, 6), (3, 7), (4, 8)],),
        ([(5, 5), (1, 3)],),  # zero-duration meeting needs 0 rooms
    ]
    for _ in range(5):
        iv = []
        for _ in range(rng.randint(2, 8)):
            s = rng.randint(0, 20)
            e = s + rng.randint(0, 10)
            iv.append((s, e))
        cases_9.append((iv,))
    tasks.append(
        Task(
            task_id=f"min_meeting_rooms_s{seed}",
            seed=seed,
            func_name="min_meeting_rooms",
            signature="def min_meeting_rooms(intervals: list[tuple[int, int]]) -> int:",
            category="intervals",
            difficulty="medium",
            prompt=(
                "Write a Python function `min_meeting_rooms(intervals)` that returns the minimum number of meeting rooms required "
                "for a list of `(start, end)` intervals. A room freed at time `t` can immediately be reused at time `t`. "
                "Zero-duration intervals `(t, t)` require 0 rooms."
            ),
            reference_code=ref_rooms,
            test_cases=[(c, {}, fn(*c)) for c in cases_9],
            check_non_mutation=True,
        )
    )

    # 10. Flatten nested dict with dot-separated keys
    ref_flat = (
        "def flatten_dict(d, parent_key='', sep='.'):\n"
        "    items = {}\n"
        "    for k, v in d.items():\n"
        "        new_key = f'{parent_key}{sep}{k}' if parent_key else str(k)\n"
        "        if isinstance(v, dict) and v:\n"
        "            items.update(flatten_dict(v, new_key, sep=sep))\n"
        "        else:\n"
        "            items[new_key] = v\n"
        "    return items\n"
    )
    ns = {}
    exec(ref_flat, ns)
    fn = ns["flatten_dict"]
    cases_10 = [
        ({},),
        ({"a": 1, "b": {"c": 2, "d": {"e": 3}}},),
        ({"a": {}, "b": {"c": []}},),
        ({"x": {"y": None}},),
    ]
    tasks.append(
        Task(
            task_id=f"flatten_dict_s{seed}",
            seed=seed,
            func_name="flatten_dict",
            signature="def flatten_dict(d: dict, parent_key: str = '', sep: str = '.') -> dict:",
            category="recursion",
            difficulty="medium",
            prompt=(
                "Write a Python function `flatten_dict(d, parent_key='', sep='.')` that recursively flattens nested dictionaries "
                "using `sep` between keys. If a nested dict is empty (`{}`), keep it as `{}` at its key rather than dropping it."
            ),
            reference_code=ref_flat,
            test_cases=[(c, {}, fn(*c)) for c in cases_10],
            check_non_mutation=True,
        )
    )

    # 11. Version string comparison
    ref_ver = (
        "def compare_versions(v1, v2):\n"
        "    p1 = [int(x) for x in v1.split('.')]\n"
        "    p2 = [int(x) for x in v2.split('.')]\n"
        "    n = max(len(p1), len(p2))\n"
        "    p1.extend([0] * (n - len(p1)))\n"
        "    p2.extend([0] * (n - len(p2)))\n"
        "    if p1 < p2:\n"
        "        return -1\n"
        "    if p1 > p2:\n"
        "        return 1\n"
        "    return 0\n"
    )
    ns = {}
    exec(ref_ver, ns)
    fn = ns["compare_versions"]
    cases_11 = [
        ("1.0", "1.0.0"),
        ("1.01", "1.001"),
        ("0.1", "1.1"),
        ("1.2", "1.10"),
        ("2.0.1", "2.0.0.9"),
    ]
    tasks.append(
        Task(
            task_id=f"compare_versions_s{seed}",
            seed=seed,
            func_name="compare_versions",
            signature="def compare_versions(v1: str, v2: str) -> int:",
            category="strings",
            difficulty="easy-medium",
            prompt=(
                "Write a Python function `compare_versions(v1, v2)` that compares two dot-separated version strings "
                "(e.g., `'1.01'` vs `'1.001'` -> `0`, `'1.2'` vs `'1.10'` -> `-1`). Return `-1` if `v1 < v2`, `1` if `v1 > v2`, and `0` if equal."
            ),
            reference_code=ref_ver,
            test_cases=[(c, {}, fn(*c)) for c in cases_11],
        )
    )

    # 12. Shortest path in 2D grid with obstacles (BFS)
    ref_bfs = (
        "def shortest_grid_path(grid):\n"
        "    from collections import deque\n"
        "    if not grid or not grid[0]:\n"
        "        return -1\n"
        "    rows, cols = len(grid), len(grid[0])\n"
        "    if grid[0][0] == 1 or grid[rows - 1][cols - 1] == 1:\n"
        "        return -1\n"
        "    if rows == 1 and cols == 1:\n"
        "        return 0\n"
        "    q = deque([(0, 0, 0)])\n"
        "    seen = {(0, 0)}\n"
        "    while q:\n"
        "        r, c, d = q.popleft()\n"
        "        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n"
        "            nr, nc = r + dr, c + dc\n"
        "            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0 and (nr, nc) not in seen:\n"
        "                if nr == rows - 1 and nc == cols - 1:\n"
        "                    return d + 1\n"
        "                seen.add((nr, nc))\n"
        "                q.append((nr, nc, d + 1))\n"
        "    return -1\n"
    )
    ns = {}
    exec(ref_bfs, ns)
    fn = ns["shortest_grid_path"]
    cases_12 = [
        ([[0]],),
        ([[1]],),
        ([[0, 0, 0], [1, 1, 0], [0, 0, 0]],),
        ([[0, 1], [1, 0]],),
        ([[0, 0, 0], [0, 1, 0], [0, 0, 0]],),
    ]
    for _ in range(4):
        r_n, c_n = rng.randint(3, 5), rng.randint(3, 5)
        g = [[1 if rng.random() < 0.25 else 0 for _ in range(c_n)] for _ in range(r_n)]
        cases_12.append((g,))
    tasks.append(
        Task(
            task_id=f"shortest_grid_path_s{seed}",
            seed=seed,
            func_name="shortest_grid_path",
            signature="def shortest_grid_path(grid: list[list[int]]) -> int:",
            category="graphs",
            difficulty="medium",
            prompt=(
                "Write a Python function `shortest_grid_path(grid)` that finds the minimum number of 4-directional steps "
                "from `(0, 0)` to `(rows-1, cols-1)` in a binary grid (`0` = open, `1` = blocked). "
                "Return `0` if already at destination (`1x1` open grid), or `-1` if unreachable or start/end is blocked."
            ),
            reference_code=ref_bfs,
            test_cases=[(c, {}, fn(*c)) for c in cases_12],
            check_non_mutation=True,
        )
    )

    return tasks


def reset(seed: int) -> list[Task]:
    """Generate a deterministic suite of tasks for the given seed."""
    return _make_tasks(seed)


def get_task(seed: int, index: int) -> Task:
    """Return a specific task by seed and index."""
    tasks = _make_tasks(seed)
    return tasks[index % len(tasks)]
