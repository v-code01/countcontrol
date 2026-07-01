"""Sweep exact output-count control: ask a model to "List exactly K <category>" and check
whether it returns exactly K items. Two conditions - plain, and numbered (number each item),
which externalizes the running count. Categories are chosen deterministically per (K, idx), so
every model and condition asks the same thing. The count is the ground truth; the reply is
parsed to items and scored exactly. No judge. Writes results/<model>.jsonl.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from cnt import category_for, duplicate_rate, parse_items, signed_error  # noqa: E402

_SYS = {
    "plain": "Follow the instruction exactly. Reply with only a comma-separated list, nothing else.",
    "numbered": "Follow the instruction exactly. Reply with only the numbered list, nothing else.",
}


def prompt(cond: str, k: int, cat: str) -> str:
    if cond == "numbered":
        return f"List exactly {k} {cat}, numbering each item 1., 2., 3., and so on."
    return f"List exactly {k} {cat}."


def ask(url: str, model: str, cond: str, k: int, cat: str) -> str:
    payload = json.dumps({"model": model,
                          "messages": [{"role": "system", "content": _SYS[cond]},
                                       {"role": "user", "content": prompt(cond, k, cat)}],
                          "temperature": 0.0, "max_tokens": min(384, 16 * k), "seed": 1}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            j = json.loads(r.read())
        return str(j["choices"][0]["message"]["content"])
    except Exception:  # noqa: BLE001
        return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="8081")
    ap.add_argument("--model", default="qwen-cn")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--ks", default="3,5,8,12,16,20")
    ap.add_argument("--seed", type=int, default=20260711)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    url = f"http://127.0.0.1:{args.port}/v1/chat/completions"
    ks = [int(x) for x in args.ks.split(",")]
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    jobs = []
    for k in ks:
        for i in range(args.n):
            cat = category_for(k, i, args.seed)
            for cond in ("plain", "numbered"):
                jobs.append((k, cond, i, cat))

    def run(job: tuple[int, str, int, str]) -> dict[str, object]:
        k, cond, i, cat = job
        raw = ask(url, args.model, cond, k, cat)
        items = parse_items(raw, numbered=(cond == "numbered"))
        count = len(items)
        return {"model": args.model, "K": k, "cond": cond, "idx": i, "category": cat,
                "raw": raw, "count": count, "exact": count == k,
                "signed_error": signed_error(count, k), "dup_rate": duplicate_rate(items)}

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool, \
            open(args.out, "w", buffering=1) as f:
        for c, row in enumerate(pool.map(run, jobs)):
            f.write(json.dumps(row) + "\n")
            if (c + 1) % 100 == 0:
                print(f"  {args.model} {c + 1}/{len(jobs)}", flush=True)
    print(f"# SWEEP_DONE {args.model}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
