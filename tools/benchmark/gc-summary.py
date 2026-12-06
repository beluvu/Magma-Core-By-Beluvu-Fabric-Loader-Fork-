#!/usr/bin/env python3
# Stage 9: summarises a JVM -Xlog:gc log. Peak = largest heap-before-GC value; retained = heap-after of the last GC.
# Both are JVM-internal and approximate. Usage: gc-summary.py <gc-log>  -> prints "peak_mb retained_mb gc_count"
import re, sys
pat = re.compile(r"(\d+)M->(\d+)M\((\d+)M\)")
peak = retained = None
count = 0
try:
    with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
        for line in f:
            if "Pause" not in line:
                continue
            m = pat.search(line)
            if not m:
                continue
            before, after = int(m.group(1)), int(m.group(2))
            peak = before if peak is None else max(peak, before)
            retained = after
            count += 1
except FileNotFoundError:
    pass
print(f"{'' if peak is None else peak} {'' if retained is None else retained} {count}")
