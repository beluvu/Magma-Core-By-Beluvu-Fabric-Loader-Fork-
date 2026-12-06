#!/usr/bin/env python3
# Stage 9: reads the Gradle/game output of one client run from stdin, echoes it, writes the full log, and extracts the
# BENCH lines of BenchmarkProbe plus the mod count. Missing values stay empty; nothing is estimated.
# Usage: extract-bench.py <variant> <run> <csv-out> <log-out>
import re, sys

variant, run, csv_out, log_out = sys.argv[1:5]
BENCH = re.compile(r"BENCH: (\w+) since_jvm_start_ms=(\d+) heap_used_mb=(\d+)")
MODS = re.compile(r"Loading (\d+) mods:")
THIRD = re.compile(r"THIRD_PARTY: fabric-language-kotlin@\S+ PASSED")

values = {}
mods = ""
third_party = "0"

with open(log_out, "w", encoding="utf-8") as log:
    for line in sys.stdin:
        log.write(line)
        sys.stdout.write(line)
        if (m := BENCH.search(line)):
            values.setdefault(m.group(1), (m.group(2), m.group(3)))
        if not mods and (m := MODS.search(line)):
            mods = m.group(1)
        if THIRD.search(line):
            third_party = "1"
sys.stdout.flush()

def get(phase, idx):
    return values.get(phase, ("", ""))[idx]

with open(csv_out, "w", encoding="utf-8") as f:
    f.write("variant,run,mods,prelaunch_ms,client_init_ms,heap_prelaunch_mb,heap_client_init_mb,third_party_ok\n")
    f.write(",".join([variant, run, mods, get("prelaunch", 0), get("client_init", 0),
                      get("prelaunch", 1), get("client_init", 1), third_party]) + "\n")
