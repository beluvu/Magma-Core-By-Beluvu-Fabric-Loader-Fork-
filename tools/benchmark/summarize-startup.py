#!/usr/bin/env python3
# Stage 11: summary of startup-all.csv (long format, see extract-startup.py).
# Cold = run 0 (single run, shown without statistics). Warm = runs 1..N.
# Per stage: median, mean, sample sd, min, max, n. The Magma-upstream difference is reported as median and mean
# difference, with Welch's t-test and two-sided p-value. Stages absent in a tree are shown as absent, not zero.
# Usage: summarize-startup.py <startup-all.csv>
import csv, sys
from collections import defaultdict
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from stats import describe, welch

TOP = [  # disjoint top-level stages inside JVM start -> BenchmarkProbe preLaunch
    ("knot.pre_load.setup", "Knot: настройка свойств и classpath (до поиска игры)"),
    ("knot.game_provider_lookup", "Knot: поиск игры (createGameProvider)"),
    ("knot.classloader_creation", "Knot: создание classloader"),
    ("knot.provider_initialize", "Knot: provider.initialize + setGameProvider"),
    ("magma.bridge_install", "Magma: установка моста (только Magma)"),
    ("discovery", "загрузчик: обнаружение модов"),
    ("resolution", "загрузчик: разрешение (ModResolver.resolve)"),
    ("setup.prepare", "загрузчик: dumpModList, remap, shuffle"),
    ("setup.add_mods", "загрузчик: извлечение и addMod"),
    ("knot.freeze", "загрузчик: freeze"),
    ("knot.class_tweakers", "post_freeze: class tweakers"),
    ("knot.mixin_bootstrap", "post_freeze: Mixin bootstrap"),
    ("knot.transformers", "post_freeze: initializeTransformers"),
    ("knot.unlock_classpath", "post_freeze: unlockClassPath"),
    ("knot.prelaunch_entrypoints", "preLaunch entrypoints (весь вызов)"),
]
ABSENT_OK = {"magma.bridge_install"}  # exists only in Magma; absent upstream by construction

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
runs = defaultdict(dict)       # (variant, run) -> metric -> value (first occurrence)
entries = defaultdict(list)    # (variant, run) -> [(key, class, kind, ns)]
for r in rows:
    key = (r["variant"], int(r["run"]))
    m, v = r["metric"], r["value"]
    if m.startswith("entry."):
        _, k, rest = m.split(".", 2)
        cls, kind = rest.rsplit(".", 1)
        entries[key].append((k, cls, kind, float(v)))
    elif m == "env":
        runs[key]["env"] = v
    else:
        runs[key].setdefault(m, v)

def ms_of(v):
    return float(v) / 1e6

def per_run(key):
    d = runs[key]
    out = {}
    if "probe.prelaunch" in d:
        out["jvm → preLaunch (probe)"] = float(d["probe.prelaunch"])
    if "probe.client_init" in d:
        out["jvm → client_init (probe)"] = float(d["probe.client_init"])
    if "marker.init_begin" in d:
        out["jvm → Knot.init (вне замера)"] = float(d["marker.init_begin"])
    if "probe.prelaunch" in d and "marker.init_begin" in d:
        out["window"] = float(d["probe.prelaunch"]) - float(d["marker.init_begin"])
    tops = {}
    for name, _ in TOP:
        if name in d:
            tops[name] = ms_of(d[name])
    out.update({name: tops[name] for name in tops})
    out["sum_top"] = sum(tops.values())
    if "window" in out:
        out["unmeasured"] = out["window"] - out["sum_top"]
    pre = [e for e in entries[key] if e[0] == "preLaunch"]
    for label, pattern in (("entry smoke preLaunch", "MagmaRuntimeSmoke"), ("entry probe preLaunch", "BenchmarkProbe")):
        vals = [e[3] for e in pre if pattern in e[1]]
        if vals:
            out[label] = ms_of(sum(vals))
    if "knot.prelaunch_entrypoints" in tops:
        out["entry other preLaunch"] = tops["knot.prelaunch_entrypoints"] - out.get("entry smoke preLaunch", 0) - out.get("entry probe preLaunch", 0)
    client = [e for e in entries[key] if e[0] == "client"]
    if client:
        out["entry client (вне окна)"] = ms_of(sum(e[3] for e in client))
    return out

def series(variant, phase, metric_fn):
    cold, warm = [], []
    for (v, run) in sorted(runs):
        if v != variant:
            continue
        val = metric_fn((v, run))
        if val is None:
            continue
        (cold if run == 0 else warm).append(val)
    return cold, warm

def fmt(d):
    return f"{d['median']:.1f} (mean {d['mean']:.1f}, σ {d['sd']:.1f}, min {d['min']:.1f}, max {d['max']:.1f}, n={d['n']})"

def getter(name):
    return lambda key: per_run(key).get(name)

labels = [("jvm → Knot.init (вне замера)", "JVM start → Knot.init, мс (только маркер)"),
          ("jvm → preLaunch (probe)", "JVM start → preLaunch (probe), мс: сравнение с этапами 9–10"),
          ("jvm → client_init (probe)", "JVM start → client_init (probe), мс")] + [(n, l) for n, l in TOP] + [
    ("window", "окно: init_begin → probe preLaunch (сумма + остаток)"),
    ("unmeasured", "не измерено внутри окна"),
    ("entry smoke preLaunch", "entry: MagmaRuntimeSmoke, preLaunch"),
    ("entry probe preLaunch", "entry: BenchmarkProbe, preLaunch"),
    ("entry other preLaunch", "entry: остальные preLaunch + накладные invokeEntrypoints"),
    ("entry client (вне окна)", "entry: client, все вызовы (после окна)"),
]

HEAD = "| Участок | Вариант | Холодный (run 0), мс | Тёплые (runs 1..N), мс: медиана, среднее, σ, min, max | Разница (медиана / среднее), мс | Welch t, p |"
print("## Magma (identical trees) против upstream")
print(HEAD)
print("|---|---|---|---|---|---|")
for name, label in labels:
    fn = getter(name)
    mc, mw = series("magma", name, fn)
    uc, uw = series("upstream", name, fn)
    if not mw and not uw and not mc and not uc:
        continue
    for variant, cold, warm in (("magma", mc, mw), ("upstream", uc, uw)):
        if not warm and not cold:
            note = "нет (по конструкции)" if name in ABSENT_OK and variant == "upstream" else "нет данных"
            print(f"| {label} | {variant} | {note} | — | — | — |")
            continue
        c = f"{cold[0]:.1f}" if cold else "—"
        w = fmt(describe(warm)) if warm else "—"
        diff = wt = ""
        if variant == "magma" and mw and uw:
            d_med = describe(mw)["median"] - describe(uw)["median"]
            d_mean = describe(mw)["mean"] - describe(uw)["mean"]
            diff = f"{d_med:+.1f} / {d_mean:+.1f}"
            res = welch(mw, uw)
            wt = f"t={res[0]:+.2f}, p={res[2]:.3f}, df={res[1]:.1f}" if res else "n/a"
        print(f"| {label} | {variant} | {c} | {w} | {diff or '—'} | {wt or '—'} |")
print()
print("## Стоимость smoke-мода: magma-asis (MagmaRuntimeSmoke в preLaunch и client) против magma (identical)")
print("| Участок | Вариант | Холодный (run 0), мс | Тёплые, мс | Разница asis − identical (медиана / среднее), мс | Welch t, p |")
print("|---|---|---|---|---|---|")
for name, label in labels + [("entry smoke preLaunch", "entry: MagmaRuntimeSmoke, preLaunch")]:
    fn = getter(name)
    ac, aw = series("magma-asis", name, fn)
    mc, mw = series("magma", name, fn)
    if not aw and not ac:
        continue
    for variant, cold, warm in (("magma-asis", ac, aw), ("magma", mc, mw)):
        if not warm and not cold:
            print(f"| {label} | {variant} | нет | — | — | — |")
            continue
        c = f"{cold[0]:.1f}" if cold else "—"
        w = fmt(describe(warm)) if warm else "—"
        diff = wt = "—"
        if variant == "magma-asis" and aw and mw:
            diff = f"{describe(aw)['median'] - describe(mw)['median']:+.1f} / {describe(aw)['mean'] - describe(mw)['mean']:+.1f}"
            res = welch(aw, mw)
            wt = f"t={res[0]:+.2f}, p={res[2]:.3f}, df={res[1]:.1f}" if res else "n/a"
        print(f"| {label} | {variant} | {c} | {w} | {diff} | {wt} |")
print()
print("Примечание: при множестве сравнений одно значение p < 0,05 ожидаемо и без эффекта; интерпретируются группы, а не отдельные строки.")
print()

print("Конфигурации (BENCH: env, одно значение на вариант, по всем запускам):")
for variant in ("magma", "upstream", "magma-asis", "magma-plain"):
    envs = {runs[k].get("env") for k in runs if k[0] == variant}
    envs.discard(None)
    print(f"- {variant}: {' | '.join(sorted(envs)) if envs else 'нет'}")
print()
print("Число запусков: " + ", ".join(
    f"{v}={sum(1 for k in runs if k[0] == v)}" for v in ("magma", "upstream", "magma-asis", "magma-plain") if any(k[0] == v for k in runs)))
