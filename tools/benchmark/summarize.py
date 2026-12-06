#!/usr/bin/env python3
# Stage 9: summarises all-runs.csv. Cold = run 1 of each variant, warm = runs 2..N. Reports median and sample
# standard deviation; the number of runs is printed so a small sample is visible. Missing values are skipped.
import csv, statistics, sys
from collections import defaultdict

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
metrics = ["mods_listed_ms", "ready_ms", "smoke_ms", "pipeline_ms", "gc_peak_before_mb", "gc_retained_after_mb"]
derived = {
    "init_ms (game start to mods listed)": lambda r: num(r, "mods_listed_ms"),
    "entrypoints_ms (mods listed to client ready)": lambda r: diff(r, "ready_ms", "mods_listed_ms"),
    "client_ready_ms (game start to ready)": lambda r: num(r, "ready_ms"),
}

def num(r, k):
    v = r.get(k, "")
    return float(v) if v not in ("", None) else None

def diff(r, a, b):
    x, y = num(r, a), num(r, b)
    return None if x is None or y is None else x - y

def stats(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return "n/a"
    med = statistics.median(vals)
    sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return f"{med:.0f} ± {sd:.0f} (n={len(vals)})"

groups = defaultdict(list)
for r in rows:
    phase = "cold" if r["run"] == "1" else "warm"
    groups[(r["variant"], phase)].append(r)

print("| Метрика | Вариант | Холодный (run 1) | Тёплые (runs 2..N) |")
print("|---|---|---|---|")
for name, fn in derived.items():
    for variant in ("magma", "upstream"):
        cold = [fn(r) for r in groups[(variant, "cold")]]
        warm = [fn(r) for r in groups[(variant, "warm")]]
        print(f"| {name} | {variant} | {stats(cold)} | {stats(warm)} |")
for m in metrics:
    for variant in ("magma", "upstream"):
        cold = [num(r, m) for r in groups[(variant, "cold")]]
        warm = [num(r, m) for r in groups[(variant, "warm")]]
        print(f"| {m} | {variant} | {stats(cold)} | {stats(warm)} |")

mods = sorted({r.get("mods", "") for r in rows})
print()
print(f"Число модов по всем запускам: {', '.join(mods)}")
print(f"Запусков: " + ", ".join(f"{v}={len(groups[(v,'cold')])+len(groups[(v,'warm')])}" for v in ('magma','upstream')))
