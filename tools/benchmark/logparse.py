#!/usr/bin/env python3
# Stage 11: shared parsing of one client log. Used by extract-startup.py and check-tree-parity.py.
import re
from collections import Counter

MOD_HEAD = re.compile(r"Loading (\d+) mods?:")
MOD_LINE = re.compile(r"^\s*(?:\|--|\\--|-)\s+(\S+) (\S+)\s*$")
STAMP = re.compile(r"^\[\d\d:\d\d:\d\d\]")
PHASE = re.compile(r"BENCH: loader phase=(\S+) duration_ns=(\d+)")
MARKER = re.compile(r"BENCH: loader marker=(\S+) since_jvm_start_ms=(\d+)")
PROBE = re.compile(r"BENCH: (prelaunch|client_init) since_jvm_start_ms=(\d+)")
ENV = re.compile(r"BENCH: env (.*)$")
ENTRY = re.compile(r"^entry\.(\w+)\.(.+)\.(instantiate|invoke)$")

def lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            yield line.rstrip("\n")

def mod_list(path):
    """Ordered list of 'id version' from the 'Loading N mods' block, or None."""
    block, active = None, False
    for line in lines(path):
        if block is None and MOD_HEAD.search(line):
            block, active = [], True
            continue
        if active:
            if STAMP.match(line):
                break
            m = MOD_LINE.match(line)
            if m:
                block.append(f"{m.group(1)} {m.group(2)}")
    return block

def env_settings(path):
    """Dict of the BENCH: env line (first one), or None."""
    for line in lines(path):
        m = ENV.search(line)
        if m:
            fields = {}
            rest = m.group(1)
            jvm = rest.split(" jvm_args=", 1)
            head = jvm[0]
            fields["jvm_args"] = jvm[1] if len(jvm) > 1 else ""
            for part in head.split():
                if "=" in part:
                    k, v = part.split("=", 1)
                    fields[k] = v
            return fields
    return None

def count_probe_calls(path):
    return Counter(m.group(1) for m in (PROBE.search(l) for l in lines(path)) if m)

def count_entry_calls(path):
    """Counter of (key, definition, kind) from entry timing lines."""
    c = Counter()
    for line in lines(path):
        m = PHASE.search(line)
        if not m:
            continue
        e = ENTRY.match(m.group(1))
        if e:
            c[(e.group(1), e.group(2), e.group(3))] += 1
    return c
