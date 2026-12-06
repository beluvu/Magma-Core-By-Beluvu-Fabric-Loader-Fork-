#!/usr/bin/env python3
# Stage 11: inserts the default-off startup profiling probes (StartupProfiler) into a loader source tree.
# Used for the upstream benchmark tree, so that upstream and Magma time the same operations with the same code.
# Only timing calls are inserted; no control flow, order or exception handling changes.
# Usage: startup_probes.py <tree-root> <profiler-source>
# Every anchor must match exactly once in the pinned upstream source, otherwise the script fails.
import pathlib, sys

BASE = "src/main/java/net/fabricmc/loader/impl/"
IMPORT = "import net.fabricmc.loader.impl.magma.StartupProfiler;\n"

KNOT = [
    ("\tpublic ClassLoader init(String[] args) {\n\t\tsetProperties(properties);",
     "\tpublic ClassLoader init(String[] args) {\n\t\tStartupProfiler.marker(\"init_begin\");\n\t\tlong preLoadStart = StartupProfiler.begin();\n\t\tsetProperties(properties);"),
    ("\t\tprovider = createGameProvider(args);\n\t\tLog.finishBuiltinConfig();\n",
     "\t\tStartupProfiler.phase(\"knot.pre_load.setup\", preLoadStart);\n\n\t\tlong lookupStart = StartupProfiler.begin();\n\t\tprovider = createGameProvider(args);\n\t\tLog.finishBuiltinConfig();\n"),
    ("FabricLoaderImpl.VERSION);\n\n\t\t// Setup classloader\n",
     "FabricLoaderImpl.VERSION);\n\t\tStartupProfiler.phase(\"knot.game_provider_lookup\", lookupStart);\n\n\t\t// Setup classloader\n\t\tlong classLoaderStart = StartupProfiler.begin();\n"),
    ("\t\tThread.currentThread().setContextClassLoader(cl);\n\n\t\tFabricLoaderImpl loader = FabricLoaderImpl.INSTANCE;\n\t\tloader.setGameProvider(provider);\n\t\tprovider.initialize(this);\n\t\tloader.load();\n\t\tloader.freeze();\n\n\t\tFabricLoaderImpl.INSTANCE.loadClassTweakers();\n\n\t\tFabricMixinBootstrap.init(getEnvironmentType(), loader);\n\t\tFabricLauncherBase.finishMixinBootstrapping();\n\n\t\tclassLoader.initializeTransformers();\n\n\t\tprovider.unlockClassPath(this);\n\t\tunlocked = true;\n",
     "\t\tThread.currentThread().setContextClassLoader(cl);\n\t\tStartupProfiler.phase(\"knot.classloader_creation\", classLoaderStart);\n\n\t\tFabricLoaderImpl loader = FabricLoaderImpl.INSTANCE;\n\t\tlong providerInitStart = StartupProfiler.begin();\n\t\tloader.setGameProvider(provider);\n\t\tprovider.initialize(this);\n\t\tStartupProfiler.phase(\"knot.provider_initialize\", providerInitStart);\n\n\t\tloader.load();\n\n\t\tlong freezeStart = StartupProfiler.begin();\n\t\tloader.freeze();\n\t\tStartupProfiler.phase(\"knot.freeze\", freezeStart);\n\n\t\tlong tweakersStart = StartupProfiler.begin();\n\t\tFabricLoaderImpl.INSTANCE.loadClassTweakers();\n\t\tStartupProfiler.phase(\"knot.class_tweakers\", tweakersStart);\n\n\t\tlong mixinStart = StartupProfiler.begin();\n\t\tFabricMixinBootstrap.init(getEnvironmentType(), loader);\n\t\tFabricLauncherBase.finishMixinBootstrapping();\n\t\tStartupProfiler.phase(\"knot.mixin_bootstrap\", mixinStart);\n\n\t\tlong transformersStart = StartupProfiler.begin();\n\t\tclassLoader.initializeTransformers();\n\t\tStartupProfiler.phase(\"knot.transformers\", transformersStart);\n\n\t\tlong unlockStart = StartupProfiler.begin();\n\t\tprovider.unlockClassPath(this);\n\t\tunlocked = true;\n\t\tStartupProfiler.phase(\"knot.unlock_classpath\", unlockStart);\n"),
    ("\t\ttry {\n\t\t\tloader.invokeEntrypoints(\"preLaunch\", PreLaunchEntrypoint.class, PreLaunchEntrypoint::onPreLaunch);\n\t\t} catch (RuntimeException e) {\n\t\t\tthrow FormattedException.ofLocalized(\"exception.initializerFailure\", e);\n\t\t}\n",
     "\t\tlong preLaunchStart = StartupProfiler.begin();\n\n\t\ttry {\n\t\t\tloader.invokeEntrypoints(\"preLaunch\", PreLaunchEntrypoint.class, PreLaunchEntrypoint::onPreLaunch);\n\t\t} catch (RuntimeException e) {\n\t\t\tthrow FormattedException.ofLocalized(\"exception.initializerFailure\", e);\n\t\t}\n\n\t\tStartupProfiler.phase(\"knot.prelaunch_entrypoints\", preLaunchStart);\n"),
    ("import net.fabricmc.loader.impl.launch.FabricMixinBootstrap;\n",
     "import net.fabricmc.loader.impl.launch.FabricMixinBootstrap;\n" + IMPORT),
]

FLI = [
    ("import net.fabricmc.loader.impl.launch.knot.Knot;\n", "import net.fabricmc.loader.impl.launch.knot.Knot;\n" + IMPORT),
    ("\tprivate void setup() throws ModResolutionException {\n\t\tboolean remapRegularMods = isDevelopmentEnvironment();",
     "\tprivate void setup() throws ModResolutionException {\n\t\tlong discoveryStart = StartupProfiler.begin();\n\t\tboolean remapRegularMods = isDevelopmentEnvironment();"),
    ("\t\tmodCandidates = discoverer.discoverMods(this, envDisabledMods);\n",
     "\t\tmodCandidates = discoverer.discoverMods(this, envDisabledMods);\n\t\tStartupProfiler.phase(\"discovery\", discoveryStart);\n"),
    ("\t\tmodCandidates = ModResolver.resolve(modCandidates, getEnvironmentType(), envDisabledMods);\n\n\t\tdumpModList(modCandidates);",
     "\t\tlong resolutionStart = StartupProfiler.begin();\n\t\tmodCandidates = ModResolver.resolve(modCandidates, getEnvironmentType(), envDisabledMods);\n\t\tStartupProfiler.phase(\"resolution\", resolutionStart);\n\n\t\tlong prepareStart = StartupProfiler.begin();\n\t\tdumpModList(modCandidates);"),
    ("\t\t// add mods\n\n\t\tfor (ModCandidateImpl mod : modCandidates) {",
     "\t\tStartupProfiler.phase(\"setup.prepare\", prepareStart);\n\n\t\t// add mods\n\n\t\tlong addModsStart = StartupProfiler.begin();\n\n\t\tfor (ModCandidateImpl mod : modCandidates) {"),
    ("\t\t\taddMod(mod);\n\t\t}\n\n\t\tmodCandidates = null;",
     "\t\t\taddMod(mod);\n\t\t}\n\n\t\tStartupProfiler.phase(\"setup.add_mods\", addModsStart);\n\n\t\tmodCandidates = null;"),
    ("\t\t\ttry {\n\t\t\t\tinvoker.accept(container.getEntrypoint());\n\t\t\t} catch (Throwable t) {",
     "\t\t\ttry {\n\t\t\t\tlong instantiateStart = StartupProfiler.begin();\n\t\t\t\tT entrypoint = container.getEntrypoint();\n\n\t\t\t\tif (StartupProfiler.ENABLED) StartupProfiler.phase(\"entry.\" + key + \".\" + container.getDefinition() + \".instantiate\", instantiateStart);\n\n\t\t\t\tlong invokeStart = StartupProfiler.begin();\n\t\t\t\tinvoker.accept(entrypoint);\n\n\t\t\t\tif (StartupProfiler.ENABLED) StartupProfiler.phase(\"entry.\" + key + \".\" + container.getDefinition() + \".invoke\", invokeStart);\n\t\t\t} catch (Throwable t) {"),
]

MR = [
    ("import net.fabricmc.loader.impl.metadata.ModDependencyImpl;\n",
     IMPORT + "import net.fabricmc.loader.impl.metadata.ModDependencyImpl;\n"),
    ("\t\tModSolver.Result result;\n\n\t\ttry {\n\t\t\tresult = ModSolver.solve(allModsSorted, modsById,\n\t\t\t\t\tselectedMods, uniqueSelectedMods);\n\t\t} catch (ContradictionException | TimeoutException e) {\n\t\t\tthrow new ModResolutionException(\"Solving failed\", e);\n\t\t}\n",
     "\t\tModSolver.Result result;\n\n\t\tlong solverStart = StartupProfiler.begin();\n\n\t\ttry {\n\t\t\tresult = ModSolver.solve(allModsSorted, modsById,\n\t\t\t\t\tselectedMods, uniqueSelectedMods);\n\t\t} catch (ContradictionException | TimeoutException e) {\n\t\t\tthrow new ModResolutionException(\"Solving failed\", e);\n\t\t}\n\n\t\tStartupProfiler.phase(\"resolution.solver\", solverStart);\n"),
]

FILES = {"launch/knot/Knot.java": KNOT, "FabricLoaderImpl.java": FLI, "discovery/ModResolver.java": MR}


def apply(root: pathlib.Path, profiler_src: pathlib.Path) -> None:
    for rel, pairs in FILES.items():
        path = root / BASE / rel
        text = path.read_text(encoding="utf-8")
        for old, new in pairs:
            count = text.count(old)
            if count != 1:
                raise SystemExit(f"anchor matched {count} times in {rel}: {old[:60]!r}")
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
    dst = root / BASE / "magma" / "StartupProfiler.java"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(profiler_src.read_text(encoding="utf-8"), encoding="utf-8")
    print("startup probes applied")


if __name__ == "__main__":
    apply(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
