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
MT="$UPSTREAM/minecraft/minecraft-test"

python3 - "$UPSTREAM" <<'PY'
import sys, json, shutil, pathlib
up = pathlib.Path(sys.argv[1])
mt = up / "minecraft/minecraft-test"
root = pathlib.Path.cwd()

gradle = (mt / "build.gradle").read_text(encoding="utf-8")
repos_old = "repositories {\n\tmavenCentral()\n}"
assert gradle.count(repos_old) == 1, "upstream repositories block changed; patch needs an update"
gradle = gradle.replace(repos_old,
    "repositories {\n\tmavenCentral()\n"
    "\tmaven {\n\t\tname = \"TerraformersMC\"\n\t\turl = \"https://maven.terraformersmc.com/releases/\"\n\t}\n"
    "\tmaven {\n\t\tname = \"FabricMC\"\n\t\turl = \"https://maven.fabricmc.net/\"\n\t}\n}")
mods_old = 'productionRuntimeMods "net.fabricmc.fabric-api:fabric-api:0.89.3+1.20.2:testmod"'
assert gradle.count(mods_old) == 1, "upstream mods block changed"
gradle = gradle.replace(mods_old, mods_old + '\n\tproductionRuntimeMods "com.terraformersmc:modmenu:7.2.2"\n'
                                   '\tproductionRuntimeMods "net.fabricmc:fabric-language-kotlin:1.10.20+kotlin.1.9.24"')
(mt / "build.gradle").write_text(gradle, encoding="utf-8")

src = root / "minecraft/minecraft-test/src/main/java/io/github/magma/test/thirdparty/ThirdPartyCheck.java"
dst = mt / "src/main/java/io/github/magma/test/thirdparty/ThirdPartyCheck.java"
dst.parent.mkdir(parents=True, exist_ok=True)
shutil.copy(src, dst)

meta_path = mt / "src/main/resources/fabric.mod.json"
meta = json.loads(meta_path.read_text(encoding="utf-8"))
meta.setdefault("entrypoints", {})["client"] = ["io.github.magma.test.thirdparty.ThirdPartyCheck"]
meta_path.write_text(json.dumps(meta, indent="  ") + "\n", encoding="utf-8")
print("upstream minecraft-test patched for the comparison")
PY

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
