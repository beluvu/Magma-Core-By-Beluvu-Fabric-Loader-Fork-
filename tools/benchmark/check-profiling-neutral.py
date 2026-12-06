#!/usr/bin/env python3
# Stage 10: checks that enabling loader profiling changes no loader output except the BENCH lines it adds.
#   --plain <log>                 the log must contain no "BENCH: loader" lines (profiling off)
#   <profiled-log> <plain-log>    the "Loading N mods" block (names and versions, in order) must be identical
# Exit status 1 on any difference. Nothing is repaired or skipped.
import re, sys

TREE = re.compile(r"^\s*(?:\|--|\\--|-)\s+(\S+) (\S+)\s*$")
HEAD = re.compile(r"Loading (\d+) mods?:")
STAMP = re.compile(r"^\[\d\d:\d\d:\d\d\]")

def mod_block(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    for i, line in enumerate(lines):
        if HEAD.search(line):
            block = []
            for nxt in lines[i + 1:]:
                if STAMP.match(nxt):
                    break
                if (m := TREE.match(nxt)):
                    block.append(f"{m.group(1)} {m.group(2)}")
            return block
    return None

def plain_check(path):
    count = sum(1 for line in open(path, encoding="utf-8") if "BENCH: loader" in line)
    print(f"profiling-off log {path}: BENCH: loader lines = {count}")
    return count == 0

if sys.argv[1] == "--plain":
    sys.exit(0 if plain_check(sys.argv[2]) else 1)

profiled, plain = sys.argv[1], sys.argv[2]
a, b = mod_block(profiled), mod_block(plain)
if a is None or b is None:
    print("mod list block not found in one of the logs")
    sys.exit(1)
if a != b:
    only_a = [m for m in a if m not in b]
    only_b = [m for m in b if m not in a]
    print(f"MOD LIST DIFFERS: profiled={len(a)} plain={len(b)} only_profiled={only_a[:10]} only_plain={only_b[:10]}")
    if not only_a and not only_b:
        print("same set, different order")
    sys.exit(1)
print(f"MOD_LIST_IDENTICAL_WITH_AND_WITHOUT_PROFILING: {len(a)} mods, same order")
sys.exit(0)
