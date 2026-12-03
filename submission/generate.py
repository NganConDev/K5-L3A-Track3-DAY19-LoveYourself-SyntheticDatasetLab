"""Generate and verify synthetic Python function dataset using Gemini API (LAB 19)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))

from env import Task, reset
from stats import compute_stats
from verifier import verify


def call_gemini(
    api_key: str,
    model: str,
    prompt: str,
    temperature: float = 0.9,
    max_tokens: int = 1024,
    timeout_s: float = 30.0,
    max_retries: int = 4,
) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        },
    }
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < max_retries:
                time.sleep(min(30.0, 5.0 * (attempt + 1)))
                continue
            raise
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = candidates[0].get("content", {}).get("parts") or []
    return "".join(p.get("text", "") for p in parts)


def format_prompt(task: Task) -> str:
    return (
        "Solve the following Python programming task.\n"
        "Return ONLY valid Python code defining the requested function (no extra explanation or top-level test code).\n\n"
        f"Signature:\n{task.signature}\n\n"
        f"Specification:\n{task.prompt}\n"
    )


def load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def main() -> int:
    base = Path(__file__).resolve().parent
    load_dotenv(base.parent / ".env")
    default_model = os.environ.get("MODEL_NAME", "gemini-2.5-flash-lite")

    parser = argparse.ArgumentParser(description="Generate and filter LAB 19 dataset with Gemini.")
    parser.add_argument("--model", default=default_model, help="Gemini model ID")
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2], help="Task seeds")
    parser.add_argument("--k", type=int, default=4, help="Rollouts per task")
    parser.add_argument("--temperature", type=float, default=0.9, help="Sampling temperature")
    parser.add_argument("--sleep", type=float, default=0.2, help="Delay between API calls (seconds)")
    parser.add_argument("--accepted", type=Path, default=base / "dataset_accepted.jsonl")
    parser.add_argument("--rejected", type=Path, default=base / "dataset_rejected.jsonl")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or os.environ.get("API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY, GOOGLE_API_KEY, or API_KEY environment variable is not set.", file=sys.stderr)
        return 1

    tasks: list[Task] = []
    for seed in args.seeds:
        tasks.extend(reset(seed))

    accepted_rows = []
    rejected_rows = []

    total_calls = len(tasks) * args.k
    done = 0
    for task in tasks:
        prompt_text = format_prompt(task)
        for rollout_idx in range(args.k):
            done += 1
            try:
                raw_output = call_gemini(
                    api_key=api_key,
                    model=args.model,
                    prompt=prompt_text,
                    temperature=args.temperature,
                )
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")
                raw_output = ""
                res_passed = False
                res_reason = f"API_HTTP_{exc.code}"
                res_detail = err_body[:200]
                res_code = ""
            except Exception as exc:
                raw_output = ""
                res_passed = False
                res_reason = "API_ERROR"
                res_detail = str(exc)[:200]
                res_code = ""
            else:
                vr = verify(task, raw_output)
                res_passed = vr.passed
                res_reason = vr.reason
                res_detail = vr.detail
                res_code = vr.extracted_code

            record = {
                "task_id": task.task_id,
                "seed": task.seed,
                "func_name": task.func_name,
                "category": task.category,
                "difficulty": task.difficulty,
                "rollout_idx": rollout_idx,
                "model": args.model,
                "temperature": args.temperature,
                "prompt": prompt_text,
                "raw_output": raw_output,
                "extracted_code": res_code,
                "passed": res_passed,
                "reason": res_reason,
                "detail": res_detail,
            }
            if res_passed:
                accepted_rows.append(record)
            else:
                rejected_rows.append(record)

            print(f"[{done}/{total_calls}] {task.task_id} r{rollout_idx}: {res_reason}")
            if args.sleep > 0:
                time.sleep(args.sleep)

    with args.accepted.open("w", encoding="utf-8") as f:
        for r in accepted_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    with args.rejected.open("w", encoding="utf-8") as f:
        for r in rejected_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    s = compute_stats(args.accepted, args.rejected)
    print("\n=== Dataset Summary ===")
    print(f"Total: {s['total_rollouts']} | Accepted: {s['accepted']} ({s['pass_rate']:.1%}) | Rejected: {s['rejected']}")
    print(f"Mixed PASS+FAIL tasks: {s['mixed_tasks']}/{s['num_tasks']}")
    print(f"Rejection reasons: {s['rejection_reasons']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
