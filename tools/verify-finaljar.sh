#!/usr/bin/env bash
# Stage 6: checks the composition of the production finalJar. Reads the jar only.
# Usage: tools/verify-finaljar.sh [path-to-jar]   (default: the magma-core jar in build/libs)
set -euo pipefail
cd "$(dirname "$0")/.."
JAR="${1:-}"
if [ -z "$JAR" ]; then
	JAR=$(ls build/libs/magma-core-*.jar 2>/dev/null | grep -v -E -- '-(fat|sources|javadoc|dev|installer)\.jar$' | head -n 1 || true)
fi
[ -n "$JAR" ] && [ -f "$JAR" ] || { echo "FAIL: finalJar not found (looked for build/libs/magma-core-*.jar)"; exit 1; }
echo "Checking $JAR"

python3 - "$JAR" <<'PY'
import sys, zipfile, collections
jar = sys.argv[1]

def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)

with zipfile.ZipFile(jar) as z:
    if z.testzip() is not None: fail("finalJar is a corrupt zip")
    names = z.namelist()

dup = [n for n, c in collections.Counter(names).items() if c > 1]
if dup: fail(f"duplicate entries in finalJar: {dup[:10]}")
print(f"OK: {len(names)} entries, no duplicate entries")

if "META-INF/MANIFEST.MF" not in names: fail("no manifest")
print("OK: manifest present")

api = [n for n in names if n.startswith("io/github/magma/api/") and n.endswith(".class")]
if "io/github/magma/api/Magma.class" not in names: fail("magma-api classes missing")
print(f"OK: {len(api)} magma-api classes, each present once")

# Nothing from tests, the smoke mod or the test mod may reach production.
forbidden = [n for n in names if "MagmaRuntimeSmoke" in n or n.startswith("io/github/magma/test/")
             or "/test/" in n or n.endswith("Test.class") or "junit" in n.lower()]
if forbidden: fail(f"test or smoke classes in production jar: {forbidden[:10]}")
print("OK: no test, smoke or test-mod classes")

licenses = [n for n in names if n.startswith("LICENSE")]
notices = [n for n in names if n.startswith("NOTICE")]
if not licenses: fail("no LICENSE file in finalJar")
if not notices: fail("no NOTICE file in finalJar")
print(f"OK: licenses {licenses}, notices {notices}")

if not any(n.startswith("META-INF/versions/17/") for n in names):
    fail("no Java 17 multi-release classes under META-INF/versions/17")
print("OK: Java 17 multi-release section present")
PY

echo "FINALJAR_CHECK: PASSED"
