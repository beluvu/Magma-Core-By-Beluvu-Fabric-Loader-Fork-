#!/usr/bin/env python3
# Stage 9: summarises all-runs.csv. Cold = run 0 of each variant, warm = runs 1..N. Reports median, sample standard
# deviation, min and max, and n. Missing values are skipped and counted, never estimated.
import csv, statistics, sys
from collections import defaultdict

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))

METRICS = [
    ("prelaunch_ms", "JVM start -> preLaunch (discovery, resolution, setup), ms"),
    ("client_init_ms", "JVM start -> client entrypoint (probe), ms"),
    ("heap_prelaunch_mb", "heap used at preLaunch, MB"),
    ("heap_client_init_mb", "heap used at client entrypoint, MB"),
    ("gc_peak_before_mb", "largest heap before a GC pause (GC log), MB"),
    ("gc_retained_after_mb", "heap after the last GC pause (GC log), MB"),
    ("gc_count", "GC pauses"),
]

def num(v):
    return float(v) if v not in ("", None) else None

def stats(values):
    total = len(values)
    vals = [v for v in values if v is not None]
    if not vals:
        return f"n/a (0 of {total})"
    med = statistics.median(vals)
    sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return f"{med:.0f} ± {sd:.0f} [min {min(vals):.0f}, max {max(vals):.0f}] n={len(vals)}"

groups = defaultdict(list)
for r in rows:
    phase = "cold" if r["run"] == "0" else "warm"
    groups[(r["variant"], phase)].append(r)

print("| Метрика | Вариант | Холодный (run 0) | Тёплые (runs 1..N) |")
print("|---|---|---|---|")
for key, label in METRICS:
    for variant in ("magma", "upstream"):
        cold = [num(r.get(key)) for r in groups[(variant, "cold")]]
        warm = [num(r.get(key)) for r in groups[(variant, "warm")]]
        print(f"| {label} | {variant} | {stats(cold)} | {stats(warm)} |")

print()
mods = sorted({r.get("mods", "") for r in rows})
ok = sorted({r.get("third_party_ok", "") for r in rows})
print(f"Число модов по всем запускам: {', '.join(mods)}")
print(f"THIRD_PARTY ok по всем запускам (1 = обе проверки пройдены): {', '.join(ok)}")
print("Запусков: " + ", ".join(f"{v}={len(groups[(v,'cold')]) + len(groups[(v,'warm')])}" for v in ("magma", "upstream")))
