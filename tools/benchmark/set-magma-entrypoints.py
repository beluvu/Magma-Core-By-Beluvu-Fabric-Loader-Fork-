#!/usr/bin/env python3
# Stage 11: sets the test-client entrypoints of the Magma tree for a benchmark run.
#   identical: the same entrypoints as the upstream tree (preLaunch: BenchmarkProbe; client: ThirdPartyCheck, BenchmarkProbe).
#              MagmaRuntimeSmoke is not invoked, so it cannot add work that upstream does not do.
#   asis:      the committed fabric.mod.json (MagmaRuntimeSmoke in preLaunch and in client). Used for the smoke-cost run.
# The committed file is restored with git for asis, so the working tree is clean afterwards.
# Usage: set-magma-entrypoints.py <magma-root> identical|asis
import json, pathlib, subprocess, sys

root, mode = pathlib.Path(sys.argv[1]), sys.argv[2]
rel = "minecraft/minecraft-test/src/main/resources/fabric.mod.json"
path = root / rel
PROBE = "io.github.magma.test.bench.BenchmarkProbe"
CHECK = "io.github.magma.test.thirdparty.ThirdPartyCheck"

if mode == "asis":
    subprocess.run(["git", "-C", str(root), "checkout", "--", rel], check=True)
elif mode == "identical":
    meta = json.loads(path.read_text(encoding="utf-8"))
    entry = meta.setdefault("entrypoints", {})
    entry["preLaunch"] = [PROBE]
    entry["client"] = [CHECK, PROBE]
    path.write_text(json.dumps(meta, indent="  ") + "\n", encoding="utf-8")
else:
    raise SystemExit("mode must be identical or asis")
print(f"magma test entrypoints: {mode}")
