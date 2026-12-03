"""Hardened verifier for unit-tested Python functions (LAB 19).

Checks:
1. Code extraction from markdown/raw output.
2. AST validation: syntax, allowlisted imports, no dangerous builtins, no top-level side effects, target function present.
3. Isolated subprocess execution with timeout, input deep-copying, non-mutation check, strict type+value equality, and sentinel token verification.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import re
import secrets
import subprocess
import sys
from typing import Any

from env import Task

ALLOWED_IMPORTS = {
    "math",
    "collections",
    "heapq",
    "itertools",
    "functools",
    "bisect",
    "re",
    "string",
    "typing",
    "dataclasses",
    "copy",
    "decimal",
    "fractions",
}

FORBIDDEN_CALLS = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "open",
    "exit",
    "quit",
    "breakpoint",
    "input",
    "globals",
    "locals",
    "vars",
    "dir",
    "getattr",
    "setattr",
    "delattr",
}

SENTINEL = "__LAB19_ALL_TESTS_PASSED__"


@dataclass
class VerifyResult:
    passed: bool
    reason: str
    detail: str = ""
    extracted_code: str = ""


def extract_code(raw_output: str) -> str:
    """Extract Python code from markdown fences or raw text."""
    if not raw_output or not raw_output.strip():
        return ""
    fenced = re.findall(r"```(?:python|py)?\s*\n(.*?)```", raw_output, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        return max(fenced, key=len).strip()
    return raw_output.strip()


def _check_ast(code: str, target_func: str) -> tuple[bool, str, str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return False, "SYNTAX_ERROR", f"line {exc.lineno}: {exc.msg}"

    has_target = False
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            if node.name == target_func:
                has_target = True
        elif isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    return False, "FORBIDDEN_IMPORT", f"import '{alias.name}' is not allowed"
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root not in ALLOWED_IMPORTS:
                return False, "FORBIDDEN_IMPORT", f"from '{node.module}' import is not allowed"
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            val = node.value
            if val is not None and not isinstance(val, (ast.Constant, ast.List, ast.Tuple, ast.Dict, ast.Set)):
                return False, "TOP_LEVEL_SIDE_EFFECT", "only constant top-level assignments are allowed"
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            # Module docstring is fine
            pass
        else:
            return False, "TOP_LEVEL_SIDE_EFFECT", f"disallowed top-level statement: {type(node).__name__}"

    if not has_target:
        return False, "MISSING_TARGET_FUNCTION", f"expected function '{target_func}' not found"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in ALLOWED_IMPORTS:
                    return False, "FORBIDDEN_IMPORT", f"import '{alias.name}' is not allowed"
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS:
                return False, "FORBIDDEN_IMPORT", f"from '{node.module}' import is not allowed"
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                return False, "FORBIDDEN_CALL", f"call to '{node.func.id}' is not allowed"
            if isinstance(node.func, ast.Attribute) and node.func.attr in {"_exit", "system", "popen"}:
                return False, "FORBIDDEN_CALL", f"call to '.{node.func.attr}' is not allowed"

    return True, "OK", ""


def _build_runner_script(code: str, task: Task, sentinel: str) -> str:
    return f"""
import copy

{code}

_cases = {task.test_cases!r}
_fn = {task.func_name}
_check_mut = {task.check_non_mutation!r}

def _strict_eq(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_strict_eq(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_strict_eq(a[k], b[k]) for k in a)
    return a == b

for idx, (args, kwargs, expected) in enumerate(_cases):
    args_copy = copy.deepcopy(args)
    kwargs_copy = copy.deepcopy(kwargs)
    try:
        res = _fn(*args_copy, **kwargs_copy)
    except BaseException as exc:
        print(f"FAIL:RUNTIME_ERROR:case {{idx}} {{type(exc).__name__}}: {{exc}}")
        raise SystemExit(1)
    if _check_mut and (args_copy != args or kwargs_copy != kwargs):
        print(f"FAIL:MUTATED_INPUT:case {{idx}}")
        raise SystemExit(1)
    if not _strict_eq(res, expected):
        print(f"FAIL:WRONG_ANSWER:case {{idx}} expected={{expected!r}} got={{res!r}}")
        raise SystemExit(1)

print({sentinel!r})
"""


def verify(task: Task, raw_output: str, timeout_s: float = 2.0) -> VerifyResult:
    """Verify candidate model output against a Task."""
    code = extract_code(raw_output)
    if not code:
        return VerifyResult(False, "EMPTY_OR_NO_CODE", "no code found in output", "")

    ok, reason, detail = _check_ast(code, task.func_name)
    if not ok:
        return VerifyResult(False, reason, detail, code)

    run_sentinel = f"__LAB19_{secrets.token_hex(12)}__"
    runner = _build_runner_script(code, task, run_sentinel)
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", runner],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return VerifyResult(False, "TIMEOUT", f"exceeded {timeout_s}s", code)

    stdout = proc.stdout.strip()
    stderr = proc.stderr.strip()

    if proc.returncode == 0 and run_sentinel in stdout.splitlines():
        return VerifyResult(True, "PASS", f"passed {len(task.test_cases)} cases", code)

    for line in stdout.splitlines():
        if line.startswith("FAIL:"):
            parts = line.split(":", 2)
            fail_reason = parts[1] if len(parts) > 1 else "WRONG_ANSWER"
            fail_detail = parts[2] if len(parts) > 2 else ""
            return VerifyResult(False, fail_reason, fail_detail, code)

    return VerifyResult(
        False,
        "RUNTIME_ERROR",
        (stderr.splitlines()[-1] if stderr else f"exit code {proc.returncode}"),
        code,
    )
