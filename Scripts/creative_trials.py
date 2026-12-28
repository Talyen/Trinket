"""Review a single round of short-form creative tests. Never modifies ad accounts."""

import argparse
import csv
from collections import defaultdict
from decimal import Decimal
from math import sqrt
from pathlib import Path

FIELDS = "platform cohort creative placement_id control settings cap minimum spend impressions starts held clicks first mature".split()


def interval(hits, total):
    """Wilson bounds for a proportion, used for screening rather than significance tests."""
    p = hits / total
    z = 1.96
    center = p + z**2 / (2 * total)
    radius = z * sqrt((p * (1 - p) + z**2 / (4 * total)) / total)
    return tuple((center + sign * radius) / (1 + z**2 / total) for sign in (-1, 1))


def review(path, metric, floor):
    groups = defaultdict(list)
    seen = set()
    committed = spent = Decimal(0)
    missing = 0
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != FIELDS:
            raise ValueError("Expected columns: " + ",".join(FIELDS))
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Wrong column count at line {reader.line_num}")
            key = row["platform"], row["cohort"]
            ident = row["platform"], row["placement_id"]
            if ident in seen or not all(row[k] for k in FIELDS[:6]):
                raise ValueError(f"Missing identity or duplicate placement at line {reader.line_num}")
            seen.add(ident)
            cap, minimum = (Decimal(row[k]) for k in ("cap", "minimum"))
            if not 10 <= minimum <= cap <= 25:
                raise ValueError(f"Check lifetime limits for {ident}")
            committed += cap
            cost = Decimal(row["spend"]) if row["spend"] else None
            if cost is None:
                missing += 1
            else:
                if not 0 <= cost <= cap:
                    raise ValueError(f"Check spend for {ident}")
                spent += cost
            num, den = {"retention": ("held", "starts"), "clicks": ("clicks", "impressions"),
                        "downloads": ("first", "clicks")}[metric]
            a, b = (int(row[k]) if row[k] else None for k in (num, den))
            score = None
            if any(n is not None and n < 0 for n in (a, b)) or (None not in (a, b) and a > b):
                raise ValueError(f"Check {num}/{den} for {ident}")
            if a is not None and b is not None and b >= floor:
                if metric != "downloads" or (row["mature"] == "yes" and cost and a >= 5):
                    lo, hi = interval(a, b)
                    if metric == "downloads":
                        lo, hi = lo * b / float(cost), hi * b / float(cost)
                    score = (lo, hi)
            groups[key].append((row, score))
    amount = "unknown" if missing == len(seen) else f"USD {spent:.2f}"
    print(f"Lifetime caps USD {committed:.2f}, reported spend {amount} ({missing} unreported)")
    candidates = set()
    for key, rows in sorted(groups.items()):
        print(*key, metric)
        if len({r["creative"] for r, _ in rows}) != len(rows):
            raise ValueError(f"Use distinct edit or settings variant names in {key}")
        controls = [score for r, score in rows if r["creative"] == r["control"]]
        if len(controls) != 1 or len({r["control"] for r, _ in rows}) != 1:
            raise ValueError(f"Specify one common control in {key}")
        eligible = sorted(((r, s) for r, s in rows if s), key=lambda item: -item[1][0])
        for r, s in rows:
            if not s:
                print("  HOLD", r["creative"], "insufficient evidence")
        for rank, (r, score) in enumerate(eligible, 1):
            if not controls[0] or len(eligible) < 2:
                action = "HOLD"
            elif not int(r[num]) or score[1] < controls[0][0]:
                action = "PAUSE"
            elif len(eligible) > 5 and score[0] == eligible[5][1][0]:
                action = "HOLD"
            elif rank > 5:
                action = "PAUSE"
            else:
                action = "CANDIDATE"
                candidates.add(r["creative"])
            print(f"  {rank} {action} {r['creative']} {score[0]:.4f}–{score[1]:.4f} {r['settings']}")
    print(f"{len(candidates)} distinct candidates. Select at most five overall after comparing costs and evidence.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?")
    parser.add_argument("--header", action="store_true", help="Print a blank round CSV header")
    parser.add_argument("--metric", choices=["retention", "clicks", "downloads"], default="retention")
    parser.add_argument("--floor", type=int, help="Minimum starts, impressions or matched clicks")
    args = parser.parse_args()
    if args.header:
        print(",".join(FIELDS))
        parser.exit()
    if not args.file:
        parser.error("Specify the round CSV file")
    if args.floor is not None and args.floor < 1:
        parser.error("Use a positive sample floor")
    review(args.file, args.metric, args.floor or {"retention": 300, "clicks": 500, "downloads": 20}[args.metric])
