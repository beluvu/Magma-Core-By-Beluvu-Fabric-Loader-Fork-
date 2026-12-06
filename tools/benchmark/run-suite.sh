#!/usr/bin/env bash
# Stage 9/10: benchmark of Magma Core and upstream Fabric Loader on the same test client.
# Usage: run-suite.sh <upstream-dir> <out-dir> [warm-runs]
# Order: finalJar is built untimed in both trees; then one cold run per variant (index 0); then the warm runs
# alternate magma/upstream (index 1..N). Then one control run, magma-plain, with loader profiling off, used to check
# that profiling adds no BENCH loader lines and changes neither the mod set nor its order.
# Only the game JVM's own timestamps and monotonic durations are used, so Gradle time is not measured.
set -uo pipefail
UPSTREAM="$1"; OUT="$(realpath -m "$2")"; RUNS="${3:-5}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$OUT"

python3 "$ROOT/tools/patch-upstream-testclient.py" "$UPSTREAM" "$ROOT" || exit 1
(cd "$ROOT" && ./gradlew finalJar --warning-mode=fail) || exit 1
(cd "$UPSTREAM" && ./gradlew finalJar --warning-mode=fail) || exit 1

fail=0
bash "$ROOT/tools/benchmark/run-once.sh" magma "$ROOT" 0 "$OUT" "$ROOT" || fail=1
bash "$ROOT/tools/benchmark/run-once.sh" upstream "$UPSTREAM" 0 "$OUT" "$ROOT" || fail=1
for run in $(seq 1 "$RUNS"); do
	bash "$ROOT/tools/benchmark/run-once.sh" magma "$ROOT" "$run" "$OUT" "$ROOT" || fail=1
	bash "$ROOT/tools/benchmark/run-once.sh" upstream "$UPSTREAM" "$run" "$OUT" "$ROOT" || fail=1
done
bash "$ROOT/tools/benchmark/run-once.sh" magma-plain "$ROOT" 1 "$OUT" "$ROOT" || fail=1

{
	head -n 1 "$OUT/magma-0.csv"
	for f in "$OUT"/magma-[0-9]*.csv "$OUT"/upstream-*.csv; do tail -n 1 "$f"; done
} > "$OUT/all-runs.csv"
python3 "$ROOT/tools/benchmark/summarize.py" "$OUT/all-runs.csv" > "$OUT/summary.md"
cat "$OUT/summary.md"

{
	head -n 1 "$OUT/startup-magma-0.csv"
	for run in $(seq 0 "$RUNS"); do tail -n 1 "$OUT/startup-magma-$run.csv"; done
} > "$OUT/startup-all.csv"
python3 "$ROOT/tools/benchmark/summarize-startup.py" "$OUT/startup-all.csv" > "$OUT/startup-summary.md"
echo; echo "## Stage 10: loader phases (profiling on)"; cat "$OUT/startup-summary.md"

echo; echo "## Stage 10: profiling neutrality"
python3 "$ROOT/tools/benchmark/check-profiling-neutral.py" --plain "$OUT/magma-plain-1.log" || fail=1
python3 "$ROOT/tools/benchmark/check-profiling-neutral.py" "$OUT/magma-1.log" "$OUT/magma-plain-1.log" || fail=1
exit $fail
