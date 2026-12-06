#!/usr/bin/env python3
# Stage 10: summarises startup-all.csv (one row per Magma profiled run). Cold = run 0, warm = runs 1..N. Reports median,
# sample standard deviation, min, max and n in milliseconds. Also reports the window (init_begin -> probe preLaunch),
# the sum of top-level measured phases and the unmeasured remainder, per run and as medians.
# Usage: summarize-startup.py <startup-all.csv>
import csv, statistics, sys
from collections import defaultdict

TOP = ["knot.pre_load", "magma.bridge_install", "discovery", "resolution", "setup.prepare", "setup.add_mods",
       "knot.freeze", "knot.post_freeze", "knot.prelaunch_entrypoints"]
NESTED = ["resolution.solver"]

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))

def ms(v):
    return float(v) / 1e6 if v not in ("", None) else None

def stats(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return f"n/a (0 of {len(values)})"
    med = statistics.median(vals)
    sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return f"{med:.1f} ± {sd:.1f} [min {min(vals):.1f}, max {max(vals):.1f}] n={len(vals)}"

derived = []
for r in rows:
    window = None
    if r["init_begin_ms"] and r["probe_prelaunch_ms"]:
        window = float(r["probe_prelaunch_ms"]) - float(r["init_begin_ms"])
    top = [ms(r.get(p + "_ns")) for p in TOP]
    measured = sum(v for v in top if v is not None) if any(v is not None for v in top) else None
    r["_window"] = window
    r["_measured"] = measured
    r["_unmeasured"] = (window - measured) if (window is not None and measured is not None) else None
    r["_phase"] = "cold" if r["run"] == "0" else "warm"
    derived.append(r)

groups = defaultdict(list)
for r in derived:
    groups[r["_phase"]].append(r)

print("| Величина | Холодный (run 0) | Тёплые (runs 1..N) |")
print("|---|---|---|")
print(f"| init_begin → preLaunch probe (окно), мс | {stats([r['_window'] for r in groups['cold']])} | {stats([r['_window'] for r in groups['warm']])} |")
for p in TOP + NESTED:
    label = p + ", мс" + (" (вложено в resolution)" if p in NESTED else "")
    print(f"| {label} | {stats([ms(r.get(p + '_ns')) for r in groups['cold']])} | {stats([ms(r.get(p + '_ns')) for r in groups['warm']])} |")
print(f"| сумма верхнеуровневых фаз, мс | {stats([r['_measured'] for r in groups['cold']])} | {stats([r['_measured'] for r in groups['warm']])} |")
print(f"| не измерено внутри окна (окно − сумма), мс | {stats([r['_unmeasured'] for r in groups['cold']])} | {stats([r['_unmeasured'] for r in groups['warm']])} |")
print()
print(f"Запусков с профилированием: {len(derived)}")
