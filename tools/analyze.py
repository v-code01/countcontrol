"""Derive the output-count-control picture for each (model, condition): exact-count accuracy by
requested count K, the count-frontier (largest K hit at >=0.5, contiguous), the mean signed
count error and duplicate rate by K (does the model under- or over-count, and does it repeat
itself), and the effect of numbering the items (frontier shift plus a paired McNemar of numbered
vs plain). Writes bench_results/frontier.md and curve.json. Pure derivation from results.
"""
from __future__ import annotations

import json
import math
import os
import sys
from typing import Callable, TypedDict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from cnt import frontier  # noqa: E402

MODELS = [("1.5B", "results/cn_15b.jsonl"), ("0.5B", "results/cn_05b.jsonl")]
CONDS = ["plain", "numbered"]
THRESH = 0.5


class Row(TypedDict):
    model: str
    K: int
    cond: str
    idx: int
    count: int
    exact: bool
    signed_error: int
    dup_rate: float


def load(path: str) -> list[Row]:
    return [json.loads(x) for x in open(path) if x.strip()]


def mcnemar_p(rescue: int, sabotage: int) -> float:
    n = rescue + sabotage
    if n == 0:
        return 1.0
    j = min(rescue, sabotage)
    return float(min(1.0, 2 * sum(math.comb(n, i) for i in range(j + 1)) / 2 ** n))


def acc_by_k(rows: list[Row], cond: str) -> dict[int, float]:
    out: dict[int, float] = {}
    for k in sorted({r["K"] for r in rows}):
        sub = [r for r in rows if r["cond"] == cond and r["K"] == k]
        if sub:
            out[k] = sum(1 for r in sub if r["exact"]) / len(sub)
    return out


def mean_by_k(rows: list[Row], cond: str, value: Callable[[Row], float]) -> dict[int, float]:
    out: dict[int, float] = {}
    for k in sorted({r["K"] for r in rows}):
        sub = [r for r in rows if r["cond"] == cond and r["K"] == k]
        if sub:
            out[k] = sum(value(r) for r in sub) / len(sub)
    return out


def analyze_model(label: str, rows: list[Row]) -> dict[str, object]:
    acc = {c: acc_by_k(rows, c) for c in CONDS}
    fronts = {c: frontier(acc[c], THRESH) for c in CONDS}
    key = {(r["K"], r["idx"], r["cond"]): r["exact"] for r in rows}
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
    return {
        "label": label,
        "acc": {c: {str(k): acc[c][k] for k in acc[c]} for c in CONDS},
        "frontier": fronts, "numbering_effect": fronts["numbered"] - fronts["plain"],
        "signed_error_plain": {str(k): v for k, v in
                               mean_by_k(rows, "plain", lambda r: float(r["signed_error"])).items()},
        "dup_rate_plain": {str(k): v for k, v in
                           mean_by_k(rows, "plain", lambda r: r["dup_rate"]).items()},
        "num_rescue": rescue, "num_sabotage": sabotage,
        "mcnemar_numbered_vs_plain": mcnemar_p(rescue, sabotage),
    }


def render(r: dict[str, object]) -> list[str]:
    acc = r["acc"]
    fr = r["frontier"]
    se = r["signed_error_plain"]
    du = r["dup_rate_plain"]
    assert isinstance(acc, dict) and isinstance(fr, dict) and isinstance(se, dict) and isinstance(du, dict)
    ks = sorted({int(k) for cell in acc.values() for k in cell})
    lines = [f"## {r['label']}", "", "  cond      " + "".join(f"K={x:<4}" for x in ks) + " frontier"]
    for c in CONDS:
        cell = acc[c]
        row = f"  {c:<8}  " + "".join(f"{cell.get(str(x), float('nan')):.2f}  " for x in ks)
        lines.append(row + f"  {fr[c]}")
    lines += ["",
              "  plain mean signed count error (negative = undercount):",
              "    " + "  ".join(f"K{x}:{se.get(str(x), 0.0):+.1f}" for x in ks),
              "  plain duplicate rate:",
              "    " + "  ".join(f"K{x}:{du.get(str(x), 0.0):.2f}" for x in ks),
              f"- numbering shifts the count-frontier by {r['numbering_effect']} "
              f"({fr['plain']} -> {fr['numbered']})",
              f"- numbered vs plain (paired): rescue {r['num_rescue']} vs sabotage "
              f"{r['num_sabotage']}, McNemar p={r['mcnemar_numbered_vs_plain']:.4g}", ""]
    return lines


def main() -> int:
    results = []
    for label, path in MODELS:
        if not os.path.exists(path):
            print(f"MISSING {path}", file=sys.stderr)
            return 1
        results.append(analyze_model(label, load(path)))
    os.makedirs("bench_results", exist_ok=True)
    with open("bench_results/curve.json", "w") as f:
        json.dump(results, f, indent=2)
    lines = ["# countcontrol: can a model output exactly the number of items you ask for?", "",
             "Ask 'List exactly K <category>' and count the items returned. Exact-count accuracy",
             "by K, the frontier (largest K hit at >=0.5), the signed count error (under/over),",
             "the duplicate rate, and whether numbering the items (externalizing the running",
             "count) helps. plain vs numbered, two model sizes.", ""]
    for r in results:
        lines += render(r)
    with open("bench_results/frontier.md", "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
