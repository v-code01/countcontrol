#!/usr/bin/env python3
"""Independent verification of the headline, sharing NO code with src/cnt.py or
tools/analyze.py. Re-reads the raw JSONL and recomputes, from scratch, exact-count accuracy by
K, the frontier, the mean signed count error, the duplicate rate, and the paired
numbered-vs-plain McNemar, then asserts: (1) plain exact-count control degrades with K and the
smaller model's frontier is shorter; (2) the failure at high K is runaway OVERCOUNTING plus
duplication, not undercounting; (3) numbering the items (an externalized running count)
substantially extends the frontier and significantly helps both models. Exit non-zero on
mismatch. Run in the ship gate.
"""
from __future__ import annotations

import json
import sys
from math import comb

PATHS = {"1.5B": "results/cn_15b.jsonl", "0.5B": "results/cn_05b.jsonl"}


def rows_of(path: str) -> list[dict[str, object]]:
    return [json.loads(x) for x in open(path) if x.strip()]


def acc_by_k(rows: list[dict[str, object]], cond: str) -> dict[int, float]:
    out: dict[int, float] = {}
    for k in sorted({int(r["K"]) for r in rows}):  # type: ignore[call-overload]
        sub = [r for r in rows if r["cond"] == cond and int(r["K"]) == k]  # type: ignore[call-overload]
        if sub:
            out[k] = sum(1 for r in sub if r["exact"]) / len(sub)
    return out


def frontier(acc: dict[int, float], thr: float = 0.5) -> int:
    best = 0
    for k in sorted(acc):
        if acc[k] >= thr:
            best = k
        else:
            break
    return best


def mean_field(rows: list[dict[str, object]], cond: str, k: int, field: str) -> float:
    sub = [r for r in rows if r["cond"] == cond and int(r["K"]) == k]  # type: ignore[call-overload]
    if not sub:
        return 0.0
    total = 0.0
    for r in sub:
        v = r[field]
        assert isinstance(v, (int, float))
        total += float(v)
    return total / len(sub)


def num_pairs(rows: list[dict[str, object]]) -> tuple[int, int]:
    key = {(r["K"], r["idx"], r["cond"]): bool(r["exact"]) for r in rows}
    rescue = sabotage = 0
    for (k, i, cond), ok in key.items():
        if cond != "plain":
            continue
        num = key.get((k, i, "numbered"))
        if num is None:
            continue
        if num and not ok:
            rescue += 1
        elif ok and not num:
            sabotage += 1
    return rescue, sabotage


def mcnemar(rescue: int, sabotage: int) -> float:
    n = rescue + sabotage
    if n == 0:
        return 1.0
    j = min(rescue, sabotage)
    return float(min(1.0, 2 * sum(comb(n, i) for i in range(j + 1)) / 2 ** n))


def main() -> int:
    data = {m: rows_of(p) for m, p in PATHS.items()}
    pf = {m: frontier(acc_by_k(data[m], "plain")) for m in PATHS}
    nf = {m: frontier(acc_by_k(data[m], "numbered")) for m in PATHS}
    maxk = {m: max(int(r["K"]) for r in data[m]) for m in PATHS}  # type: ignore[call-overload]

    degrade_ok = overcount_ok = numbering_ok = True
    for m in PATHS:
        rows = data[m]
        se = mean_field(rows, "plain", maxk[m], "signed_error")
        dhi = mean_field(rows, "plain", maxk[m], "dup_rate")
        dlo = mean_field(rows, "plain", 3, "dup_rate")
        if pf[m] > 16:                                 # plain control must break by K=20
            degrade_ok = False
        if not (se > 0 and dhi > dlo):                 # overcount + more duplication at high K
            overcount_ok = False
        rescue, sabotage = num_pairs(rows)
        p = mcnemar(rescue, sabotage)
        if not (nf[m] > pf[m] and rescue > sabotage and p < 0.05):
            numbering_ok = False
        print(f"  {m}: plain frontier {pf[m]}, numbered frontier {nf[m]}; "
              f"K{maxk[m]} signed err {se:+.1f}, dup rate {dhi:.2f} (vs {dlo:.2f} at K3); "
              f"numbering rescue {rescue} vs sabotage {sabotage} (p={p:.3g})")

    small_shorter = pf["0.5B"] <= pf["1.5B"]
    print(f"  plain count control degrades with K, small frontier <= large: "
          f"{degrade_ok and small_shorter}")
    print(f"  high-K failure is overcounting + duplication (not undercount): {overcount_ok}")
    print(f"  numbering extends the frontier and significantly helps (both): {numbering_ok}")

    if degrade_ok and small_shorter and overcount_ok and numbering_ok:
        print("VERIFY OK: without an explicit counter models overshoot and duplicate; numbering "
              "the running count fixes it")
        return 0
    print("VERIFY FAILED", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
