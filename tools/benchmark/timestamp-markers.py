#!/usr/bin/env python3
# Stage 9: reads the Gradle/game output of one client run from stdin, echoes it, and records when the markers
# appear (monotonic clock, ms since the first game log line). Writes one CSV row. Missing markers are left empty;
# nothing is estimated.
# Usage: timestamp-markers.py <variant> <run> <gc-log> <csv-out> <log-out>
import re, sys, time

variant, run, gc_log, csv_out, log_out = sys.argv[1:6]
MARK_FIRST = re.compile(r"\[\d\d:\d\d:\d\d\] \[")
MARK_MODS = re.compile(r"Loading (\d+) mods:")
MARK_READY = re.compile(r"THIRD_PARTY: fabric-language-kotlin@\S+ PASSED")
MARK_SMOKE = re.compile(r"MAGMA_RUNTIME_SMOKE: PASSED")

t_begin = time.monotonic()
t_first = t_mods = t_ready = t_smoke = None
mods = None

with open(log_out, "w", encoding="utf-8") as log:
    for line in sys.stdin:
        now = (time.monotonic() - t_begin) * 1000.0
        log.write(line)
        sys.stdout.write(line)
        if t_first is None and MARK_FIRST.search(line):
            t_first = now
        if t_mods is None and (m := MARK_MODS.search(line)):
            t_mods, mods = now, int(m.group(1))
        if t_ready is None and MARK_READY.search(line):
            t_ready = now
        if t_smoke is None and MARK_SMOKE.search(line):
            t_smoke = now
sys.stdout.flush()

t_end = (time.monotonic() - t_begin) * 1000.0
base = t_first or 0.0

def rel(t):
    return "" if t is None else f"{t - base:.0f}"

with open(csv_out, "w", encoding="utf-8") as f:
    f.write("variant,run,first_line_ms,mods_listed_ms,ready_ms,smoke_ms,mods,pipeline_ms\n")
    f.write(",".join([variant, run, "0" if t_first is not None else "", rel(t_mods), rel(t_ready), rel(t_smoke),
                      "" if mods is None else str(mods), f"{t_end:.0f}"]) + "\n")
