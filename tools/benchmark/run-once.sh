#!/usr/bin/env bash
# Stage 9/10/11: one client run of a variant. Usage: run-once.sh <variant> <project-dir> <run-index> <out-dir> <magma-root>
# Run index 0 is the cold run of a variant; 1..N are warm runs. Writes <out>/<variant>-<run>.{log,csv,gc.log} and
# <out>/startup-<variant>-<run>.csv (long format, see extract-startup.py). Loader profiling is on for every variant
# except "*-plain", which is the control run with profiling off. Exit status is the Gradle status.
set -uo pipefail
VARIANT="$1"; DIR="$2"; RUN="$3"; OUT="$(realpath -m "$4")"; ROOT="$5"
mkdir -p "$OUT"
GC="$OUT/$VARIANT-$RUN.gc.log"
rm -f "$GC"

STARTUP=("-Pbenchmark.startup=true")
case "$VARIANT" in
	*-plain) STARTUP=() ;;
esac

(cd "$DIR" && ./gradlew :minecraft:minecraft-test:runProductionAutoTestClient --stacktrace --warning-mode=fail \
    "-Pbenchmark.gclog=$GC" "${STARTUP[@]}" 2>&1) \
  | python3 "$ROOT/tools/benchmark/extract-bench.py" "$VARIANT" "$RUN" "$OUT/$VARIANT-$RUN.csv" "$OUT/$VARIANT-$RUN.log"
status=${PIPESTATUS[0]}
read -r peak retained gcs < <(python3 "$ROOT/tools/benchmark/gc-summary.py" "$GC")
python3 - "$OUT/$VARIANT-$RUN.csv" "$peak" "$retained" "$gcs" <<'PY'
import sys
path, peak, retained, gcs = sys.argv[1:5]
lines = open(path, encoding="utf-8").read().splitlines()
lines[0] += ",gc_peak_before_mb,gc_retained_after_mb,gc_count"
lines[1] += f",{peak},{retained},{gcs}"
open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
PY
python3 "$ROOT/tools/benchmark/extract-startup.py" "$VARIANT" "$RUN" "$OUT/$VARIANT-$RUN.log" "$OUT/startup-$VARIANT-$RUN.csv"
echo "run $VARIANT-$RUN gradle_status=$status"
exit $status
