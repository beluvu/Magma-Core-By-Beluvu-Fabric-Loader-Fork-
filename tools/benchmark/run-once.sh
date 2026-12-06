#!/usr/bin/env bash
# Stage 9: one client run of a variant. Usage: run-once.sh <variant> <project-dir> <run-index> <out-dir> <magma-root>
# Run index 0 is the cold run of a variant; 1..N are warm runs. Writes <out>/<variant>-<run>.{log,csv,gc.log}.
# Exit status is the Gradle status.
set -uo pipefail
VARIANT="$1"; DIR="$2"; RUN="$3"; OUT="$(realpath -m "$4")"; ROOT="$5"
mkdir -p "$OUT"
GC="$OUT/$VARIANT-$RUN.gc.log"
rm -f "$GC"

(cd "$DIR" && ./gradlew :minecraft:minecraft-test:runProductionAutoTestClient --stacktrace --warning-mode=fail \
    "-Pbenchmark.gclog=$GC" 2>&1) \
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
echo "run $VARIANT-$RUN gradle_status=$status"
exit $status
