#!/usr/bin/env python3
# Stage 12: statistics for provider.initialize (MinecraftGameProvider.initialize and the calls it makes).
# Reads the long-format CSV written by run-suite.sh (variant,run,metric,value) and prints Markdown tables for
# magma (identical trees) against upstream. Top-level rows are disjoint; nested rows are shown separately and must
# not be added to the top-level sum. Unattributed time is computed, not estimated.
# Usage: summarize-provider.py <startup-all.csv>
import csv, sys
from collections import defaultdict
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from stats import describe, welch

TOP = [  # direct children of knot.provider_initialize, disjoint
    ("game.initialize.runtime_namespace", "runtime namespace (MappingConfiguration: includes full mapping read on first call)"),
    ("game.initialize.namespace_detection", "namespace detection (properties and mapping namespaces)"),
    ("game.initialize.deobfuscate", "deobfuscation call (only when game and runtime namespaces differ)"),
    ("game.initialize.log_jars", "log jars added to the classpath"),
    ("game.initialize.log_handler", "log handler setup (Log4j or SLF4J)"),
    ("game.initialize.locate_entrypoints", "GameTransformer.locateEntrypoints (all patches)"),
]
NESTED = [  # inside the parents above; never added to the top-level sum
    ("mappings.read_full", "  inside runtime namespace: full mapping read"),
    ("mappings.read_meta", "  inside runtime namespace: metadata-only read"),
    ("game.deobfuscate.remap", "  inside deobfuscation: remap (first launch only)"),
    ("game.patch.EntrypointPatch", "  inside locate_entrypoints: EntrypointPatch"),
    ("game.patch.BrandingPatch", "  inside locate_entrypoints: BrandingPatch"),
    ("game.patch.EntrypointPatchFML125", "  inside locate_entrypoints: EntrypointPatchFML125"),
    ("game.patch.TinyFDPatch", "  inside locate_entrypoints: TinyFDPatch"),
    ("game.patches.add_classes", "  inside locate_entrypoints: writing patched classes (ClassWriter)"),
    ("game.log_handler.load_class", "  inside log handler setup: loading the handler class into the target loader"),
    ("game.log_handler.init", "  inside log handler setup: instantiating the handler and Log.init"),
    ("log4j.static.manifest_check", "    inside handler init: Log4j static init, manifest check"),
    ("log4j.static.patch_jndi", "    inside handler init: Log4j static init, JNDI patch"),
    ("log4j.get_context", "      inside JNDI patch: LogManager.getContext (Log4j core start)"),
    ("log4j.remove_lookups", "      inside JNDI patch: removing substitution lookups"),
    ("log4j.get_logger", "      inside replay: first LogManager.getLogger (Log4j core start)"),
    ("log.replay", "    inside Log.init: replay of buffered loader messages"),
    ("log.close_old", "    inside Log.init: closing the previous handler"),
]
TOTAL = ("knot.provider_initialize", "provider.initialize (total, from Knot)")
VARIANTS = ("magma", "upstream")

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
values = defaultdict(lambda: defaultdict(dict))  # variant -> metric -> run -> ms
for r in rows:
    if r["variant"] not in VARIANTS or r["metric"].startswith(("entry.", "marker.", "probe.", "env")):
        continue
    run = int(r["run"])
    values[r["variant"]][r["metric"]].setdefault(run, float(r["value"]) / 1e6)  # ns -> ms, first occurrence

def series(variant, metric):
    """Returns (cold, warm list) in ms; warm runs are 1..N."""
    d = values[variant].get(metric, {})
    return d.get(0), [d[k] for k in sorted(d) if k != 0]

def fmt(x):
    return f"{x:.1f}"

def stat_row(label, variant, metric):
    cold, warm = series(variant, metric)
    if not warm:
        if cold is None:
            return f"| {label} | {variant} | — | нет значений |"
        return f"| {label} | {variant} | {fmt(cold)} | не выполнялось в тёплых запусках |"
    s = describe(warm)
    cold_s = fmt(cold) if cold is not None else "—"
    return (f"| {label} | {variant} | {cold_s} | {fmt(s['median'])} (mean {fmt(s['mean'])}, σ {fmt(s['sd'])}, "
            f"min {fmt(s['min'])}, max {fmt(s['max'])}, n={s['n']}) |")

def compare_row(label, metric):
    cm, wm = series("magma", metric)
    cu, wu = series("upstream", metric)
    if not wm or not wu:
        return f"| {label} | — | — | — | нет значений |"
    a, b = describe(wm), describe(wu)
    w = welch(wm, wu)
    p = "—" if w is None else f"t={w[0]:+.2f}, p={w[2]:.3f}, df={w[1]:.1f}"
    return (f"| {label} | {fmt(a['median'])} | {fmt(b['median'])} | "
            f"{a['median'] - b['median']:+.1f} / {a['mean'] - b['mean']:+.1f} | {p} |")

print("## Stage 12: provider.initialize, по участкам (тёплые запуски, мс)")
print()
print("| Участок | Вариант | Холодный (run 0), мс | Тёплые (runs 1..N), мс |")
print("|---|---|---|---|")
for metric, label in TOP + NESTED + [TOTAL]:
    for v in VARIANTS:
        print(stat_row(label, v, metric))
print()
print("## Stage 12: сравнение Magma (identical) и upstream, тёплые запуски")
print()
print("| Участок | Magma медиана | upstream медиана | Разница мед. / сред. | Welch |")
print("|---|---|---|---|---|")
for metric, label in TOP + NESTED + [TOTAL]:
    print(compare_row(label, metric))
print()

print("## Stage 12: сумма верхнего уровня и необъяснённый остаток (по запускам)")
print()
print("| Вариант | Запуск | Сумма 6 участков, мс | provider.initialize, мс | Остаток, мс |")
print("|---|---|---|---|---|")
for variant in VARIANTS:
    runs = sorted(values[variant].get(TOTAL[0], {}))
    residuals = []
    for run in runs:
        total = values[variant][TOTAL[0]][run]
        parts = [values[variant].get(m, {}).get(run, 0.0) for m, _ in TOP]
        rest = total - sum(parts)
        residuals.append(rest)
        if run in (0, 1):
            print(f"| {variant} | {run} | {sum(parts):.1f} | {total:.1f} | {rest:.1f} |")
    if residuals:
        warm_res = residuals[1:] if len(residuals) > 1 else residuals
        d = describe(warm_res)
        print(f"| {variant} | тёплые, медиана | — | — | {d['median']:.1f} (mean {d['mean']:.1f}, σ {d['sd']:.1f}, n={d['n']}) |")
print()
print("Примечание: вложенные строки входят в родительские участки и не суммируются. Остаток — это то, что")
print("provider.initialize делает вне отдельно измеренных участков; он не распределяется по операциям.")
