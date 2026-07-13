#!/usr/bin/env python3
"""
phase_b_metrics.py
------------------
Research Task 5, Phase B - ground truth for the derived metrics I use to check
the language models' JUDGMENT answers. Standard library only.

Two metrics are defined here, both stated explicitly because a model cannot
reason about a metric I have not articulated.

METRIC 1 - "Most improved driver"
    The largest positive change in average points scored PER RACE between the
    first half of the season (rounds 1-12) and the second half (rounds 13-24).
    Eligibility: a driver must have raced at least 3 times in EACH half (screens
    out mid-season substitutes with meaningless tiny samples).
    This mirrors the definition suggested in the assignment.

METRIC 2 - Coach-question profile (qualifying vs race day vs reliability)
    For each team and driver:
      * Qualifying strength  = average starting grid position (lower is better)
      * Race-day execution   = average places gained (grid - finish) on
                               classified finishes (positive = gains places)
      * Reliability          = DNF rate (retirements / races entered)
      * Points               = total race points
    These let me answer, for a chosen team, whether the bigger weakness is
    Saturday (qualifying) or Sunday (race pace / reliability), and which driver
    has the most upside to develop into a "game changer".

Usage:
    python phase_b_metrics.py [path/to/f1_2025_results.csv]
"""

import csv
import sys
from collections import defaultdict

MIN_RACES_PER_HALF = 3
FIRST_HALF_LAST_ROUND = 12
DRIVER_MIN_RACES = 10  # "regular" driver threshold for the coach table


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _b(x):
    return str(x).strip().lower() == "true"


# ---------------------------------------------------------------------------
# Metric 1 - most improved
# ---------------------------------------------------------------------------
def most_improved(rows):
    races = defaultdict(lambda: [0, 0])
    points = defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        half = 0 if int(r["round"]) <= FIRST_HALF_LAST_ROUND else 1
        d = r["driver_name"]
        races[d][half] += 1
        points[d][half] += float(r["points"])

    table = []
    for d in races:
        r1, r2 = races[d]
        p1, p2 = points[d]
        if r1 < MIN_RACES_PER_HALF or r2 < MIN_RACES_PER_HALF:
            continue
        ppr1, ppr2 = p1 / r1, p2 / r2
        table.append({"driver": d, "ppr_h1": ppr1, "ppr_h2": ppr2,
                      "improvement": ppr2 - ppr1})
    table.sort(key=lambda x: x["improvement"], reverse=True)
    return table


# ---------------------------------------------------------------------------
# Metric 2 - coach-question profiles
# ---------------------------------------------------------------------------
def _blank():
    return {"n": 0, "grid": 0, "finish": 0, "points": 0.0, "dnf": 0,
            "gained": 0.0, "gained_n": 0}


def coach_profiles(rows):
    teams, drivers = {}, {}
    for r in rows:
        g, p, pts = int(r["grid"]), int(r["position"]), float(r["points"])
        dnf, fin = _b(r["dnf"]), _b(r["finished"])
        for tbl, key in ((teams, r["constructor"]), (drivers, r["driver_name"])):
            a = tbl.setdefault(key, _blank())
            a["n"] += 1
            a["grid"] += g
            a["finish"] += p
            a["points"] += pts
            if dnf:
                a["dnf"] += 1
            if fin:
                a["gained"] += (g - p)
                a["gained_n"] += 1
    return teams, drivers


def _summ(a):
    return {
        "n": a["n"],
        "avg_grid": a["grid"] / a["n"],
        "avg_finish": a["finish"] / a["n"],
        "points": a["points"],
        "dnf_rate": a["dnf"] / a["n"],
        "avg_gained": (a["gained"] / a["gained_n"]) if a["gained_n"] else 0.0,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "f1_2025_results.csv"
    rows = load(path)

    # ----- Metric 1 -----
    table = most_improved(rows)
    print("METRIC 1 - MOST IMPROVED DRIVER (2025)")
    print("Def: largest gain in avg points/race, rounds 1-12 vs 13-24; >=3 races each half.")
    print("=" * 74)
    print(f"{'driver':<24}{'ppr H1':>8}{'ppr H2':>8}{'change':>9}")
    print("-" * 74)
    for row in table:
        print(f"{row['driver']:<24}{row['ppr_h1']:>8.2f}{row['ppr_h2']:>8.2f}{row['improvement']:>+9.2f}")
    w = table[0]
    print(f"\nMost improved: {w['driver']} ({w['ppr_h1']:.2f} -> {w['ppr_h2']:.2f} ppr, {w['improvement']:+.2f})")
    fr = {r["driver"] for r in sorted(table, key=lambda x: -x["ppr_h1"])[:5]}
    bk = next(r for r in table if r["driver"] not in fr)
    print(f"Biggest midfield breakout (excl. top-5 H1 scorers): {bk['driver']} ({bk['improvement']:+.2f})")

    # ----- Metric 2 -----
    teams, drivers = coach_profiles(rows)
    print("\n\nMETRIC 2 - COACH PROFILES")
    print("Qualifying = avg grid (lower better) | Race day = avg places gained "
          "(grid-finish, +=gains) | Reliability = DNF rate")
    print("=" * 74)
    print("\nTEAMS (sorted by points)")
    print(f"{'team':<18}{'avg_grid':>9}{'avg_fin':>9}{'gained':>8}{'dnf%':>7}{'points':>8}")
    for name, a in sorted(teams.items(), key=lambda kv: -kv[1]["points"]):
        s = _summ(a)
        print(f"{name:<18}{s['avg_grid']:>9.2f}{s['avg_finish']:>9.2f}"
              f"{s['avg_gained']:>+8.2f}{s['dnf_rate']*100:>6.0f}%{s['points']:>8.0f}")

    print(f"\nDRIVERS (>= {DRIVER_MIN_RACES} races, sorted by places gained on race day)")
    print(f"{'driver':<24}{'avg_grid':>9}{'avg_fin':>9}{'gained':>8}{'dnf%':>7}{'points':>8}")
    dsum = {d: _summ(a) for d, a in drivers.items() if a["n"] >= DRIVER_MIN_RACES}
    for name, s in sorted(dsum.items(), key=lambda kv: -kv[1]["avg_gained"]):
        print(f"{name:<24}{s['avg_grid']:>9.2f}{s['avg_finish']:>9.2f}"
              f"{s['avg_gained']:>+8.2f}{s['dnf_rate']*100:>6.0f}%{s['points']:>8.0f}")


if __name__ == "__main__":
    main()
