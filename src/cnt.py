"""cnt core: a deterministic category picker plus the output-count-control reductions the study
needs - a robust parser that turns a model's list reply (comma-separated, one-per-line, or
numbered, possibly with a trailing sentence) into items, the signed count error, the duplicate
rate, and the count-frontier over the requested count K. Deterministic and exact; the ground
truth is the requested integer, no judge.
"""
from __future__ import annotations

import random
import re
from typing import Mapping, Sequence

CATEGORIES = [
    "fruits", "animals", "colors", "countries", "sports", "vegetables",
    "musical instruments", "tools", "trees", "metals",
]

_NUM = re.compile(r"^\s*\d+[.)]\s*(.+?)\s*$")
_LEAD_NUM = re.compile(r"^\s*\d+[.)]\s*")


def category_for(k: int, idx: int, seed: int) -> str:
    """A deterministic category for cell (k, idx), so every model and condition asks the same
    thing for the same slot.
    """
    return random.Random(f"{seed}:{k}:{idx}").choice(CATEGORIES)


def _clean(s: str) -> str:
    s = _LEAD_NUM.sub("", s.strip()).strip().strip(".;").strip()
    if s.lower().startswith("and "):
        s = s[4:].strip()
    return s


def parse_items(text: str, numbered: bool) -> list[str]:
    """Items from a list reply. Numbered replies are read off the 'N.' markers; otherwise the
    first comma-bearing line is split on commas, or each non-empty line is an item. Leading
    numbering and trailing punctuation are stripped, and a trailing explanatory line (no comma)
    is ignored. Only tokens containing a letter are kept.
    """
    lines = text.splitlines()
    if numbered:
        items = [_clean(m.group(1)) for line in lines for m in [_NUM.match(line)] if m]
        items = [i for i in items if any(c.isalpha() for c in i)]
        if items:
            return items
    comma_lines = [line for line in lines if "," in line]
    if comma_lines:
        parts = comma_lines[0].split(",")
    else:
        parts = [line for line in lines if line.strip()]
    out = [_clean(p) for p in parts]
    return [i for i in out if any(c.isalpha() for c in i)]


def signed_error(count: int, k: int) -> int:
    """count - k: negative is an undercount, positive an overcount."""
    return count - k


def duplicate_rate(items: Sequence[str]) -> float:
    """1 - distinct/total (case-insensitive), a measure of how often the model repeats itself."""
    if not items:
        return 0.0
    distinct = len({i.lower() for i in items})
    return 1.0 - distinct / len(items)


def frontier(acc_by_k: Mapping[int, float], threshold: float) -> int:
    """Largest requested count solved at or above `threshold`, counting only the contiguous run
    from the smallest count up. 0 if the smallest count already fails.
    """
    best = 0
    for k in sorted(acc_by_k):
        if acc_by_k[k] >= threshold:
            best = k
        else:
            break
    return best
