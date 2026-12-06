#!/usr/bin/env python3
# Stage 8/9: patches a checkout of upstream Fabric Loader so that its minecraft-test runs the same third-party mods
# and the same ThirdPartyCheck probe as Magma Core. Usage: patch-upstream-testclient.py <upstream-dir> <magma-root>
# Optional GC log: the benchmark passes -Pbenchmark.gclog=<file>; the block below is a no-op without it.
import sys, json, shutil, pathlib

up = pathlib.Path(sys.argv[1])
root = pathlib.Path(sys.argv[2])
mt = up / "minecraft/minecraft-test"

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
gradle += ("\n// Benchmark only: GC log of the game JVM, enabled by -Pbenchmark.gclog=<file>.\n"
           "if (project.hasProperty('benchmark.gclog')) {\n"
           "\ttasks.named('runProductionAutoTestClient') {\n"
           "\t\tjvmArgs.add(\"-Xlog:gc:file=${project.property('benchmark.gclog')}:time,uptime\")\n"
           "\t}\n}\n")
gradle += ("\n// Stage 11 benchmark only: loader phase profiling, enabled by -Pbenchmark.startup=true.\n"
           "if (project.hasProperty('benchmark.startup')) {\n"
           "\ttasks.named('runProductionAutoTestClient') {\n"
           "\t\tjvmArgs.add('-Dmagma.benchmark.startup=true')\n"
           "\t}\n}\n")
(mt / "build.gradle").write_text(gradle, encoding="utf-8")

for rel in ["io/github/magma/test/thirdparty/ThirdPartyCheck.java", "io/github/magma/test/bench/BenchmarkProbe.java"]:
    src = root / "minecraft/minecraft-test/src/main/java" / rel
    dst = mt / "src/main/java" / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)

meta_path = mt / "src/main/resources/fabric.mod.json"
meta = json.loads(meta_path.read_text(encoding="utf-8"))
entry = meta.setdefault("entrypoints", {})
entry["client"] = ["io.github.magma.test.thirdparty.ThirdPartyCheck", "io.github.magma.test.bench.BenchmarkProbe"]
entry["preLaunch"] = ["io.github.magma.test.bench.BenchmarkProbe"]
meta_path.write_text(json.dumps(meta, indent="  ") + "\n", encoding="utf-8")
# Stage 11: the same startup timing probes as Magma Core (no behaviour change; see startup_probes.py)
import importlib.util
spec = importlib.util.spec_from_file_location("startup_probes", root / "tools/benchmark/startup_probes.py")
probes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probes)
probes.apply(up, root / "src/main/java/net/fabricmc/loader/impl/magma/StartupProfiler.java")
print("upstream minecraft-test patched")
