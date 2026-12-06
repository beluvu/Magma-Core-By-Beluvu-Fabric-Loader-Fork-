#!/usr/bin/env bash
# Stage 8: runs the same third-party test client on upstream Fabric Loader (base commit cb9523b) and compares the
# loaded mod lists with Magma Core's client log. Usage: tools/compare-upstream.sh <upstream-dir> <magma-client-log>
#
# The upstream copy of minecraft-test gets the same repositories, mods and ThirdPartyCheck probe as ours,
# and nothing else. The probe uses only Fabric Loader API, so it runs on upstream as is.
set -euo pipefail
UPSTREAM="${1:?usage: compare-upstream.sh <upstream-dir> <magma-client-log>}"
MAGMA_LOG="${2:?usage: compare-upstream.sh <upstream-dir> <magma-client-log>}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

python3 "$ROOT/tools/patch-upstream-testclient.py" "$UPSTREAM" "$ROOT"

(cd "$UPSTREAM" && ./gradlew :minecraft:minecraft-test:runProductionAutoTestClient --stacktrace --warning-mode=fail 2>&1 | tee "$ROOT/upstream-client.log")

python3 - "$MAGMA_LOG" "$ROOT/upstream-client.log" <<'PY'
import re, sys

def loaded_mods(path):
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    start = next((i for i, l in enumerate(lines) if re.search(r"Loading \d+ mods:", l)), None)
    if start is None:
        sys.exit(f"FAIL: no 'Loading N mods' block in {path}")
    expected = int(re.search(r"Loading (\d+) mods:", lines[start]).group(1))
    mods = set()
    for line in lines[start + 1:]:
        if re.match(r"^\[\d\d:\d\d:\d\d\]", line):
            break
        m = re.match(r"^\s*(?:\|--|\\--|-)\s+(\S+) (\S+)\s*$", line)
        if m:
            mods.add((m.group(1), m.group(2)))
    if len(mods) != expected:
        sys.exit(f"FAIL: {path} announces {expected} mods but {len(mods)} parsed")
    return mods

magma = loaded_mods(sys.argv[1])
upstream = loaded_mods(sys.argv[2])
print(f"magma-core: {len(magma)} mods, upstream: {len(upstream)} mods")
only_magma = sorted(magma - upstream)
only_upstream = sorted(upstream - magma)
for mod in only_magma:
    print(f"ONLY IN MAGMA CORE: {mod[0]} {mod[1]}")
for mod in only_upstream:
    print(f"ONLY IN UPSTREAM: {mod[0]} {mod[1]}")
if only_magma or only_upstream:
    sys.exit("FAIL: loaded mod sets differ")
print("MOD_SETS_IDENTICAL")
PY

echo "== upstream third-party check"
bash "$ROOT/tools/check-third-party.sh" "$ROOT/upstream-client.log"
echo "COMPARE_UPSTREAM: PASSED"
