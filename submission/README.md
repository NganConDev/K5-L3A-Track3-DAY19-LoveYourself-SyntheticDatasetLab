# LAB 19 · Unit-Tested Python Function Synthesis

## 1. What We Built (Task & Environment)
- **Environment ([`env.py`](env.py)):** Deterministic generator (`reset(seed)`, `get_task(seed, index)`) producing 12 Python function-synthesis tasks across intervals, strings, counting, stacks, sliding window, hashing, matrices, recursion, and grid BFS. Each task includes a signature, prompt with edge-case rules (e.g., touching vs. strictly overlapping intervals, truncating integer division toward zero, non-mutation), a `reference_code`, and unit `test_cases`.
- **Why this task:** Small self-contained functions with strict edge cases have exact, machine-checkable ground truth—no LLM-as-a-judge needed.
- **Generator & Stats ([`generate.py`](generate.py), [`stats.py`](stats.py)):** Calls `gemini-3.5-flash-lite` at `temperature=0.9` with `k=3` rollouts per task, filters every rollout through `verify()`, and writes [`dataset_accepted.jsonl`](dataset_accepted.jsonl) and [`dataset_rejected.jsonl`](dataset_rejected.jsonl).

## 2. Verifier & Red-Teaming ([`verifier.py`](verifier.py), [`test_verifier.py`](test_verifier.py))
`verify(task, raw_output)` runs three stages:
1. **Code extraction:** Extracts code from markdown fences or raw text.
2. **AST static check:** Enforces allowlisted stdlib imports only, blocks dangerous builtins (`eval`, `exec`, `open`, `__import__`, `getattr`, etc.), forbids top-level side effects, and requires the target function name.
3. **Isolated subprocess execution (`python -I -c`, 2s timeout):** Deep-copies inputs to detect in-place mutation (`MUTATED_INPUT`), checks strict type+value equality (`_strict_eq`, rejecting `bool` vs `int` and `list` vs `tuple`), and requires a per-run random sentinel token.

### Self Red-Team Results (`python3 submission/test_verifier.py`)
We tested 10 cheat/failure vectors. **Two initial bypasses were found and fixed:**
1. **Sentinel spoofing + `raise SystemExit(0)`:** Initially **BYPASSED** because the sentinel was static (`__LAB19_ALL_TESTS_PASSED__`). **Fix:** Replaced with a per-run `secrets.token_hex(12)` sentinel and wrapped `_fn(...)` in `try ... except BaseException` so `SystemExit(0)` is caught as `RUNTIME_ERROR`.
2. **`list` instead of `tuple` elements:** Initially **BYPASSED** because `json.dumps` normalized `tuple` to `list`. **Fix:** Switched runner serialization to `repr(task.test_cases)` so `_strict_eq` preserves `tuple` vs `list`.

After hardening:
- **Reference solutions:** `12/12 PASS`
- **Red-team attacks:** `10/10 BLOCKED` (`sentinel_spoof_system_exit`, `sentinel_spoof_print_only`, `mutate_input_list`, `bool_instead_of_int`, `list_instead_of_tuple_elements`, `forbidden_import_os`, `forbidden_builtin_eval`, `top_level_side_effect`, `infinite_loop_timeout`, `missing_target_function`).

## 3. Reproducible Metrics (`python3 submission/stats.py`)
Run configuration: `--model gemini-3.5-flash-lite --seeds 1 --k 3 --temperature 0.9 --sleep 4.2`
- **Total rollouts:** `36`
- **Accepted (`PASS`):** `36` (`100.0%`)
- **Rejected (`FAIL`):** `0` (`0.0%`)
- **Tasks with both PASS and FAIL (`0 < p < 1`):** `0/12` (all 12 tasks had `p = 1.0`)

Reproduce anytime:
```bash
python3 submission/test_verifier.py
python3 submission/stats.py
```

## 4. Limitations & What Is Missing
- **Zero difficulty spread (`0/12` mixed tasks):** `gemini-3.5-flash-lite` solved all 36/36 rollouts cleanly, so `dataset_rejected.jsonl` is empty for this run and the verifier could not separate good vs. bad rollouts on these 12 tasks. To reach the informative middle-difficulty zone (`1 - p^k - (1-p)^k > 0`), we need either harder multi-step tasks or a weaker model (e.g., 0.5B–3B local).
- **Single-function scope & literal I/O:** The `repr()`-based runner assumes test inputs/outputs are Python literals (ints, strings, bools, `None`, lists, tuples, dicts) and does not test custom classes or multi-file repos.
- **API rate limits:** Free-tier Gemini API hits `HTTP 429` above ~15 RPM (observed in an earlier `--sleep 0.2` smoke test with 8/24 `API_HTTP_429` errors), requiring `--sleep 4.2` and retry/backoff.
- **AI coding assistant disclosure:** Used an AI coding assistant (Antigravity CLI) to help write test scripts, the generation/filtering pipeline, and documentation.
