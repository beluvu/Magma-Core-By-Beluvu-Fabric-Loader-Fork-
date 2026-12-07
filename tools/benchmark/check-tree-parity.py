#!/usr/bin/env python3
# Stage 11: checks that the Magma and upstream benchmark trees are comparable and that profiling is neutral.
# Required (exit 1 if violated):
#   1. mod list of the Magma profiled run equals the upstream run: same set and same order
#   2. same Java version, processors, max heap and JVM arguments (BENCH: env line)
#   3. same number of calls per entrypoint class (entry timing lines) and probe calls, for Magma and upstream
#   4. no MagmaRuntimeSmoke call in the identical Magma run or in upstream
#   5. profiling off (plain run): no loader timing lines; mod list and probe calls equal to the profiled run
# Informational: classpath entry count, and the MagmaRuntimeSmoke calls in the asis run (expected 2: preLaunch + client).
# Usage: check-tree-parity.py <magma-profiled.log> <upstream.log> <magma-plain.log> [magma-asis.log]
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from logparse import mod_list, env_settings, count_probe_calls, count_entry_calls

magma, upstream, plain = sys.argv[1:4]
asis = sys.argv[4] if len(sys.argv) > 4 else None
failures = []

def check(ok, message):
    print(("OK   " if ok else "FAIL ") + message)
    if not ok:
        failures.append(message)

m_mods, u_mods = mod_list(magma), mod_list(upstream)
check(m_mods is not None and u_mods is not None, "mod lists found in both logs")
if m_mods and u_mods:
    check(sorted(m_mods) == sorted(u_mods), f"mod set identical ({len(m_mods)} vs {len(u_mods)})")
    check(m_mods == u_mods, "mod load order identical")

me, ue = env_settings(magma), env_settings(upstream)
check(me is not None and ue is not None, "BENCH: env line present in both runs")
if me and ue:
    def normalise(value):
        # the two trees live in different directories, so the jar paths differ; compare jar names and order instead
        out = []
        for arg in (value or "").split(" "):
            if arg.startswith("-Dfabric.addMods="):
                arg = "-Dfabric.addMods=" + ":".join(j.rsplit("/", 1)[-1] for j in arg.split("=", 1)[1].split(":"))
            out.append(arg)
        return " ".join(out)
    for key in ("java", "processors", "max_heap_mb"):
        check(me.get(key) == ue.get(key), f"{key} identical: magma={me.get(key)!r} upstream={ue.get(key)!r}")
    check(normalise(me.get("jvm_args")) == normalise(ue.get("jvm_args")),
          "jvm_args identical (test-mod jar paths compared by file name)")
    print(f"INFO classpath_entries: magma={me.get('classpath_entries')} upstream={ue.get('classpath_entries')}")

me_calls, ue_calls = count_entry_calls(magma), count_entry_calls(upstream)
check(me_calls == ue_calls and len(me_calls) > 0,
      f"entrypoint calls per class identical ({sum(me_calls.values())} vs {sum(ue_calls.values())})")
smoke_m = sum(v for (k, c, kind), v in me_calls.items() if "MagmaRuntimeSmoke" in c)
smoke_u = sum(v for (k, c, kind), v in ue_calls.items() if "MagmaRuntimeSmoke" in c)
check(smoke_m == 0 and smoke_u == 0, f"no MagmaRuntimeSmoke call in identical Magma ({smoke_m}) or upstream ({smoke_u})")

pm, pu, pp = count_probe_calls(magma), count_probe_calls(upstream), count_probe_calls(plain)
check(pm == pu and pm["prelaunch"] == 1 and pm["client_init"] == 1,
      f"probe calls identical (magma {dict(pm)}, upstream {dict(pu)})")

plain_loader = sum(1 for line in open(plain, encoding="utf-8", errors="replace") if "BENCH: loader" in line)
check(plain_loader == 0, f"profiling-off run prints no BENCH: loader lines ({plain_loader})")
check(count_probe_calls(plain) == pm, f"profiling does not change probe calls (off {dict(count_probe_calls(plain))})")
p_mods = mod_list(plain)
check(p_mods == m_mods, "profiling does not change mod list or order")

if asis:
    a_calls = count_entry_calls(asis)
    smoke_a = {kind: v for (k, c, kind), v in a_calls.items() if "MagmaRuntimeSmoke" in c}
    print(f"INFO asis run MagmaRuntimeSmoke calls by kind: {smoke_a} (total {sum(smoke_a.values())}; expected 2 per launch)")

print()
if failures:
    print(f"PARITY FAILED: {len(failures)} check(s)")
    sys.exit(1)
print("PARITY_OK")
