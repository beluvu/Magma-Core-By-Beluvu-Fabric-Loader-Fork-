#!/usr/bin/env bash
# Stage 6: builds the magma-api jar twice from clean and compares SHA-256.
# This checks rebuild identity of magma-api only. It does not check finalJar or the root project.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="$(mktemp -d)"
JAR="magma-api/build/libs/magma-api-0.1.0-SNAPSHOT.jar"

./gradlew :magma-api:clean :magma-api:jar --stacktrace --warning-mode fail
cp "$JAR" "$OUT/first.jar"
./gradlew :magma-api:clean :magma-api:jar --stacktrace --warning-mode fail
cp "$JAR" "$OUT/second.jar"

A=$(sha256sum "$OUT/first.jar" | cut -d' ' -f1)
B=$(sha256sum "$OUT/second.jar" | cut -d' ' -f1)
echo "first:  $A"
echo "second: $B"
if [ "$A" != "$B" ]; then
	echo "REPRODUCIBLE_CHECK: FAILED (artifacts differ between two clean builds)"
	exit 1
fi
echo "REPRODUCIBLE_CHECK: PASSED for magma-api (two clean builds, identical SHA-256)"
