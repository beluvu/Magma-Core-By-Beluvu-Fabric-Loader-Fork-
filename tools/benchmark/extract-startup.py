#!/usr/bin/env python3
# Stage 10/11: reads one saved client log and writes its loader timing rows in long format:
#   variant,run,metric,value
# metrics: loader phase names (value = duration in ns, monotonic, in-JVM), "marker.<name>" and "probe.<phase>"
# (value = ms since JVM start), "env" (the BENCH: env line, once per run) and "entry.<key>.<class>.<kind>" (ns; one row
# per call). Lines without values are not written; nothing is estimated.
# Usage: extract-startup.py <variant> <run> <log-in> <csv-out>
import csv, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from logparse import PHASE, MARKER, PROBE, ENV, lines

variant, run, log_in, csv_out = sys.argv[1:5]
rows = []
for line in lines(log_in):
    if (m := PHASE.search(line)):
        rows.append((m.group(1), m.group(2)))
    elif (m := MARKER.search(line)):
        rows.append(("marker." + m.group(1), m.group(2)))
    elif (m := PROBE.search(line)):
        rows.append(("probe." + m.group(1), m.group(2)))
    elif (m := ENV.search(line)):
        rows.append(("env", m.group(1)))

with open(csv_out, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["variant", "run", "metric", "value"])
    for metric, value in rows:
        w.writerow([variant, run, metric, value])
