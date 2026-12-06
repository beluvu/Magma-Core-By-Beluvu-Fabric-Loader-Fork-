#!/usr/bin/env bash
# Stage 6: checks the magma-api artifacts that ':magma-api:publishToMavenLocal' actually wrote.
# Reads files only; needs no credentials. Usage: tools/verify-maven-local.sh [maven-local-dir]
set -euo pipefail
VERSION="0.1.0-SNAPSHOT"
REPO="${1:-$HOME/.m2/repository}"
DIR="$REPO/io/github/magma/magma-api/$VERSION"

for f in "magma-api-$VERSION.jar" "magma-api-$VERSION-sources.jar" "magma-api-$VERSION.pom"; do
	[ -f "$DIR/$f" ] || { echo "FAIL: missing $DIR/$f"; exit 1; }
done

python3 - "$DIR" "$VERSION" <<'PY'
import sys, zipfile, collections, xml.etree.ElementTree as ET
directory, version = sys.argv[1], sys.argv[2]
ns = {"m": "http://maven.apache.org/POM/4.0.0"}

def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)

# POM: coordinates, no dependencies, no repositories or signing.
pom = ET.parse(f"{directory}/magma-api-{version}.pom").getroot()
def text(path):
    node = pom.find(path, ns)
    return node.text if node is not None else None
if text("m:groupId") != "io.github.magma": fail("pom groupId")
if text("m:artifactId") != "magma-api": fail("pom artifactId")
if text("m:version") != version: fail("pom version")
if pom.find("m:dependencies", ns) is not None: fail("pom declares dependencies, expected none")
if pom.find("m:repositories", ns) is not None: fail("pom declares repositories")
print(f"POM OK: io.github.magma:magma-api:{version}, no dependencies")

# Jars: valid zip, API classes present exactly once, no test or smoke classes, licenses present.
for name in [f"magma-api-{version}.jar", f"magma-api-{version}-sources.jar"]:
    with zipfile.ZipFile(f"{directory}/{name}") as z:
        if z.testzip() is not None: fail(f"{name} is a corrupt zip")
        names = z.namelist()
        dup = [n for n, c in collections.Counter(names).items() if c > 1]
        if dup: fail(f"{name} has duplicate entries: {dup[:5]}")
        if "META-INF/LICENSE" not in names: fail(f"{name} has no META-INF/LICENSE")
        if "META-INF/NOTICE" not in names: fail(f"{name} has no META-INF/NOTICE")
        if name.endswith("-sources.jar"):
            if "io/github/magma/api/Magma.java" not in names: fail(f"{name} misses Magma.java")
        else:
            if "io/github/magma/api/Magma.class" not in names: fail(f"{name} misses Magma.class")
            if any(n.startswith("net/fabricmc/") for n in names): fail(f"{name} contains net/fabricmc classes")
            bad = [n for n in names if "Test" in n or n.startswith("io/github/magma/test/")]
            if bad: fail(f"{name} contains test classes: {bad[:5]}")
            if not any(n.startswith("io/github/magma/api/event/") for n in names): fail(f"{name} misses event package")
    print(f"JAR OK: {name} ({len(names)} entries, no duplicates, licenses present)")
PY

echo "MAVEN_LOCAL_CHECK: PASSED ($DIR)"
