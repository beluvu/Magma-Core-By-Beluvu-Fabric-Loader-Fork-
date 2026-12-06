#!/usr/bin/env python3
# Stage 10: reads one saved client log and extracts the loader phase markers printed when -Dmagma.benchmark.startup=true.
# Durations are the in-JVM monotonic values (nanoTime), in nanoseconds. Missing phases stay empty; nothing is estimated.
# The window is the wall-clock offset from JVM start: init_begin (Knot.init entry) to the BenchmarkProbe preLaunch line.
# Usage: extract-startup.py <variant> <run> <log-in> <csv-out>
import re, sys

variant, run, log_in, csv_out = sys.argv[1:5]

PHASES = [
    "knot.pre_load",
    "magma.bridge_install",
    "discovery",
    "resolution",
    "resolution.solver",
    "setup.prepare",
    "setup.add_mods",
    "knot.freeze",
    "knot.post_freeze",
    "knot.prelaunch_entrypoints",
]
PHASE = re.compile(r"BENCH: loader phase=(\S+) duration_ns=(\d+)")
MARKER = re.compile(r"BENCH: loader marker=(\S+) since_jvm_start_ms=(\d+)")
PROBE = re.compile(r"BENCH: prelaunch since_jvm_start_ms=(\d+)")

phases = {}
markers = {}
probe = ""
with open(log_in, encoding="utf-8") as log:
    for line in log:
        if (m := PHASE.search(line)):
            phases.setdefault(m.group(1), m.group(2))
        elif (m := MARKER.search(line)):
            markers.setdefault(m.group(1), m.group(2))
        elif (m := PROBE.search(line)):
            probe = probe or m.group(1)

with open(csv_out, "w", encoding="utf-8") as f:
    f.write("variant,run,init_begin_ms,probe_prelaunch_ms," + ",".join(f"{p}_ns" for p in PHASES) + "\n")
    f.write(",".join([variant, run, markers.get("init_begin", ""), probe]
                     + [phases.get(p, "") for p in PHASES]) + "\n")
