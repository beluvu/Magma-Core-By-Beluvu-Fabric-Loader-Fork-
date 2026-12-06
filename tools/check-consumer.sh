#!/usr/bin/env bash
# Stage 6: the external consumer project must compile and run against magma-api from Maven Local.
# Run after ':magma-api:publishToMavenLocal'. The consumer has its own settings.gradle and is not
# part of the Magma Core build.
set -euo pipefail
cd "$(dirname "$0")/.."
./gradlew -p tools/consumer-check verifyClasspath run --stacktrace --warning-mode fail 2>&1 | tee consumer-check.log
grep -q "CLASSPATH_OK" consumer-check.log || { echo "FAIL: classpath check did not pass"; exit 1; }
grep -q "CONSUMER_OK" consumer-check.log || { echo "FAIL: consumer did not print CONSUMER_OK"; exit 1; }
echo "CONSUMER_CHECK: PASSED"
