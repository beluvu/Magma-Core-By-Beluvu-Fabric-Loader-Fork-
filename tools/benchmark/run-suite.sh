#!/usr/bin/env bash
# Stage 9/10/11: benchmark of Magma Core and upstream Fabric Loader on the same test client.
# Usage: run-suite.sh <upstream-dir> <out-dir> [warm-runs]
# Both trees get the same test entrypoints (Magma: set-magma-entrypoints.py identical) and the same startup probes.
# Order: upstream is patched; finalJar is built untimed in both trees; one cold run per variant (index 0); warm runs
# alternate magma/upstream (1..N); then magma-plain (profiling off, identical entrypoints) for the neutrality checks;
# then magma-asis (committed entrypoints, including MagmaRuntimeSmoke) for the smoke-cost run; the committed file is
# restored at the end. Only in-JVM timestamps and monotonic durations are used, not Gradle time.
set -uo pipefail
UPSTREAM="$1"; OUT="$(realpath -m "$2")"; RUNS="${3:-10}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$OUT"

python3 "$ROOT/tools/patch-upstream-testclient.py" "$UPSTREAM" "$ROOT" || exit 1
python3 "$ROOT/tools/benchmark/set-magma-entrypoints.py" "$ROOT" identical || exit 1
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

python3 "$ROOT/tools/benchmark/set-magma-entrypoints.py" "$ROOT" asis || fail=1
for run in $(seq 1 5); do
	bash "$ROOT/tools/benchmark/run-once.sh" magma-asis "$ROOT" "$run" "$OUT" "$ROOT" || fail=1
done
python3 "$ROOT/tools/benchmark/set-magma-entrypoints.py" "$ROOT" asis || fail=1

{
	head -n 1 "$OUT/magma-0.csv"
	for f in "$OUT"/magma-[0-9]*.csv "$OUT"/upstream-*.csv; do tail -n 1 "$f"; done
} > "$OUT/all-runs.csv"
python3 "$ROOT/tools/benchmark/summarize.py" "$OUT/all-runs.csv" > "$OUT/summary.md"
cat "$OUT/summary.md"

{
	echo "variant,run,metric,value"
	for f in "$OUT"/startup-*.csv; do tail -n +2 "$f"; done
} > "$OUT/startup-all.csv"
python3 "$ROOT/tools/benchmark/summarize-startup.py" "$OUT/startup-all.csv" > "$OUT/startup-summary.md"
echo; echo "## Stage 11: loader and entrypoint timings (profiling on)"; cat "$OUT/startup-summary.md"
python3 "$ROOT/tools/benchmark/summarize-provider.py" "$OUT/startup-all.csv" > "$OUT/provider-summary.md"
echo; echo "## Stage 12: provider.initialize breakdown (profiling on)"; cat "$OUT/provider-summary.md"

echo; echo "## Stage 11: tree parity and profiling neutrality"
python3 "$ROOT/tools/benchmark/check-tree-parity.py" "$OUT/magma-1.log" "$OUT/upstream-1.log" "$OUT/magma-plain-1.log" "$OUT/magma-asis-1.log" || fail=1
exit $fail
