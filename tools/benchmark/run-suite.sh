#!/usr/bin/env bash
# Stage 9: alternating benchmark of Magma Core and upstream Fabric Loader on the same test client.
# Usage: run-suite.sh <upstream-dir> <out-dir> [runs]
# Run 1 of each variant is "cold"; runs 2..N are "warm" (Gradle, Loom and OS caches populated).
set -uo pipefail
UPSTREAM="$1"; OUT="$(realpath -m "$2")"; RUNS="${3:-5}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$OUT"

python3 "$ROOT/tools/patch-upstream-testclient.py" "$UPSTREAM" "$ROOT" || exit 1

fail=0
for run in $(seq 1 "$RUNS"); do
	bash "$ROOT/tools/benchmark/run-once.sh" magma "$ROOT" "$run" "$OUT" "$ROOT" || fail=1
	bash "$ROOT/tools/benchmark/run-once.sh" upstream "$UPSTREAM" "$run" "$OUT" "$ROOT" || fail=1
done

# Merge CSV rows (one header) and summarise.
{
	head -n 1 "$OUT/magma-1.csv"
	for f in "$OUT"/magma-*.csv "$OUT"/upstream-*.csv; do tail -n 1 "$f"; done
} > "$OUT/all-runs.csv"
python3 "$ROOT/tools/benchmark/summarize.py" "$OUT/all-runs.csv" > "$OUT/summary.md"
cat "$OUT/summary.md"
exit $fail
