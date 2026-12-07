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

# Stage 12: probes inside provider.initialize (MinecraftGameProvider) and what it calls directly.
# Paths are relative to the tree root. Same text in the Magma tree and the upstream pin (verified with git show).
GAME_IMPORT = "import net.fabricmc.loader.impl.magma.StartupProfiler;\n"
GAME_MC = "minecraft/src/main/java/net/fabricmc/loader/impl/game/minecraft/MinecraftGameProvider.java"
GAME_TRANSFORMER = "src/main/java/net/fabricmc/loader/impl/game/patch/GameTransformer.java"
GAME_HELPER = "src/main/java/net/fabricmc/loader/impl/game/GameProviderHelper.java"
GAME_MAPPINGS = "src/main/java/net/fabricmc/loader/impl/launch/MappingConfiguration.java"

GAME_FILES = {
    GAME_MC: [
        ("import net.fabricmc.loader.impl.launch.MappingConfiguration;\n",
         "import net.fabricmc.loader.impl.launch.MappingConfiguration;\n" + GAME_IMPORT),
        ("\t\tMappingConfiguration config = launcher.getMappingConfiguration();\n\t\tString runtimeNs = config.getRuntimeNamespace();\n",
         "\t\tMappingConfiguration config = launcher.getMappingConfiguration();\n\n\t\tlong runtimeNsStart = StartupProfiler.begin();\n\t\tString runtimeNs = config.getRuntimeNamespace();\n\t\tStartupProfiler.phase(\"game.initialize.runtime_namespace\", runtimeNsStart);\n"),
        ("\t\tString gameNs = System.getProperty(SystemProperties.GAME_MAPPING_NAMESPACE);\n",
         "\t\tlong namespaceStart = StartupProfiler.begin();\n\t\tString gameNs = System.getProperty(SystemProperties.GAME_MAPPING_NAMESPACE);\n"),
        ("\t\tif (!gameNs.equals(runtimeNs)) { // game is obfuscated / in another namespace -> remap\n",
         "\t\tStartupProfiler.phase(\"game.initialize.namespace_detection\", namespaceStart);\n\n\t\tif (!gameNs.equals(runtimeNs)) { // game is obfuscated / in another namespace -> remap\n"),
        ("\t\t\tobfJars = GameProviderHelper.deobfuscate(obfJars,\n",
         "\t\t\tlong deobfStart = StartupProfiler.begin();\n\t\t\tobfJars = GameProviderHelper.deobfuscate(obfJars,\n"),
        ("\t\t\t\t\tlauncher);\n\n\t\t\tfor (int i = 0; i < gameJars.size(); i++) {\n\t\t\t\tPath newJar",
         "\t\t\t\t\tlauncher);\n\t\t\tStartupProfiler.phase(\"game.initialize.deobfuscate\", deobfStart);\n\n\t\t\tfor (int i = 0; i < gameJars.size(); i++) {\n\t\t\t\tPath newJar"),
        ("\t\t\t\tlogHandlerCls = launcher.loadIntoTarget(logHandlerClsName);\n",
         "\t\t\t\tlong loadStart = StartupProfiler.begin();\n\t\t\t\tlogHandlerCls = launcher.loadIntoTarget(logHandlerClsName);\n\t\t\t\tStartupProfiler.phase(\"game.log_handler.load_class\", loadStart);\n"),
        ("\t\t\tLog.init((LogHandler) logHandlerCls.getConstructor().newInstance());\n",
         "\t\t\tlong initStart = StartupProfiler.begin();\n\t\t\tLog.init((LogHandler) logHandlerCls.getConstructor().newInstance());\n\t\t\tStartupProfiler.phase(\"game.log_handler.init\", initStart);\n"),
        ("\t\t// Load the logger libraries on the platform CL when in a unit test\n",
         "\t\tlong logJarsStart = StartupProfiler.begin();\n\n\t\t// Load the logger libraries on the platform CL when in a unit test\n"),
        ("\t\tsetupLogHandler(launcher, true);\n\n\t\ttransformer.locateEntrypoints(launcher, gameJars);\n",
         "\t\tStartupProfiler.phase(\"game.initialize.log_jars\", logJarsStart);\n\n\t\tlong logHandlerStart = StartupProfiler.begin();\n\t\tsetupLogHandler(launcher, true);\n\t\tStartupProfiler.phase(\"game.initialize.log_handler\", logHandlerStart);\n\n\t\tlong locateStart = StartupProfiler.begin();\n\t\ttransformer.locateEntrypoints(launcher, gameJars);\n\t\tStartupProfiler.phase(\"game.initialize.locate_entrypoints\", locateStart);\n"),
    ],
    GAME_TRANSFORMER: [
        ("import net.fabricmc.loader.impl.launch.FabricLauncher;\n",
         "import net.fabricmc.loader.impl.launch.FabricLauncher;\n" + GAME_IMPORT),
        ("\t\t\tfor (GamePatch patch : patches) {\n\t\t\t\tpatch.process(launcher, classSource, classNode -> patchedClassNodes.put(classNode.name, classNode));\n\t\t\t}\n",
         "\t\t\tfor (GamePatch patch : patches) {\n\t\t\t\tlong patchStart = StartupProfiler.begin();\n\t\t\t\tpatch.process(launcher, classSource, classNode -> patchedClassNodes.put(classNode.name, classNode));\n\t\t\t\tif (StartupProfiler.ENABLED) StartupProfiler.phase(\"game.patch.\" + patch.getClass().getSimpleName(), patchStart);\n\t\t\t}\n"),
        ("\t\t\tfor (ClassNode patchedClassNode : patchedClassNodes.values()) {\n\t\t\t\taddPatchedClass(patchedClassNode);\n\t\t\t}\n",
         "\t\t\tlong addClassesStart = StartupProfiler.begin();\n\n\t\t\tfor (ClassNode patchedClassNode : patchedClassNodes.values()) {\n\t\t\t\taddPatchedClass(patchedClassNode);\n\t\t\t}\n\n\t\t\tStartupProfiler.phase(\"game.patches.add_classes\", addClassesStart);\n"),
    ],
    GAME_HELPER: [
        ("import net.fabricmc.loader.impl.launch.MappingConfiguration;\n",
         "import net.fabricmc.loader.impl.launch.MappingConfiguration;\n" + GAME_IMPORT),
        ("\t\t\tFiles.createDirectories(deobfJarDir);\n\t\t\tdeobfuscate0(inputFiles, outputFiles, tmpFiles, mappingConfig.getMappings(), sourceNamespace, targetNamespace, launcher);\n",
         "\t\t\tlong remapStart = StartupProfiler.begin();\n\t\t\tFiles.createDirectories(deobfJarDir);\n\t\t\tdeobfuscate0(inputFiles, outputFiles, tmpFiles, mappingConfig.getMappings(), sourceNamespace, targetNamespace, launcher);\n\t\t\tStartupProfiler.phase(\"game.deobfuscate.remap\", remapStart);\n"),
    ],
    GAME_MAPPINGS: [
        ("import net.fabricmc.loader.impl.FabricLoaderImpl;\n",
         "import net.fabricmc.loader.impl.FabricLoaderImpl;\n" + GAME_IMPORT),
        ("\tprivate void initializeMappings(boolean metaOnly) {\n\t\tif (initializedMappings || initializedMetadata && metaOnly) return;\n\n\t\tlong time = System.nanoTime();\n",
         "\tprivate void initializeMappings(boolean metaOnly) {\n\t\tif (initializedMappings || initializedMetadata && metaOnly) return;\n\n\t\tlong mappingsStart = StartupProfiler.begin();\n\t\tlong time = System.nanoTime();\n"),
        ("\t\tLog.debug(LogCategory.MAPPINGS, \"Loading mappings%s took %.2f ms\"",
         "\t\tif (StartupProfiler.ENABLED) StartupProfiler.phase(metaOnly ? \"mappings.read_meta\" : \"mappings.read_full\", mappingsStart);\n\n\t\tLog.debug(LogCategory.MAPPINGS, \"Loading mappings%s took %.2f ms\""),
    ],
}


def apply_game(root: pathlib.Path) -> None:
    for rel, pairs in GAME_FILES.items():
        path = root / rel
        text = path.read_text(encoding="utf-8")
        for old, new in pairs:
            count = text.count(old)
            if count != 1:
                raise SystemExit(f"game anchor matched {count} times in {rel}: {old[:60]!r}")
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
    print("game provider probes applied")


FILES = {"launch/knot/Knot.java": KNOT, "FabricLoaderImpl.java": FLI, "discovery/ModResolver.java": MR}


# Stage 13: probes inside the Log4j handler static initializer and Log.init replay.
LOG4J_FILE = "minecraft/src/main/java/net/fabricmc/loader/impl/game/minecraft/Log4jLogHandler.java"
LOG_FILE = "src/main/java/net/fabricmc/loader/impl/util/log/Log.java"
LOG_IMPORT = "import net.fabricmc.loader.impl.magma.StartupProfiler;\n"

LOG_FILES = {
    LOG4J_FILE: [
        ("import net.fabricmc.loader.impl.util.ManifestUtil;\n",
         LOG_IMPORT + "import net.fabricmc.loader.impl.util.ManifestUtil;\n"),
        ("\t\t\tcategory.data = ret = LogManager.getLogger(category.toString());\n",
         "\t\t\tlong getLoggerStart = StartupProfiler.begin();\n\t\t\tcategory.data = ret = LogManager.getLogger(category.toString());\n\t\t\tStartupProfiler.phase(\"log4j.get_logger\", getLoggerStart);\n"),
        ("\tstatic {\n\t\tif (needsLookupRemoval()) {\n\t\t\tpatchJndi();\n\t\t} else {\n",
         "\tstatic {\n\t\tlong manifestStart = StartupProfiler.begin();\n\t\tboolean needsRemoval = needsLookupRemoval();\n\t\tStartupProfiler.phase(\"log4j.static.manifest_check\", manifestStart);\n\n\t\tif (needsRemoval) {\n\t\t\tlong jndiStart = StartupProfiler.begin();\n\t\t\tpatchJndi();\n\t\t\tStartupProfiler.phase(\"log4j.static.patch_jndi\", jndiStart);\n\t\t} else {\n"),
        ("\tprivate static void patchJndi() {\n\t\tLoggerContext context = LogManager.getContext(false);\n",
         "\tprivate static void patchJndi() {\n\t\tlong ctxStart = StartupProfiler.begin();\n\t\tLoggerContext context = LogManager.getContext(false);\n\t\tStartupProfiler.phase(\"log4j.get_context\", ctxStart);\n"),
        ("\t\tremoveSubstitutionLookups(false);\n\t}\n",
         "\t\tlong removeStart = StartupProfiler.begin();\n\t\tremoveSubstitutionLookups(false);\n\t\tStartupProfiler.phase(\"log4j.remove_lookups\", removeStart);\n\t}\n"),
    ],
    LOG_FILE: [
        ("import java.util.IllegalFormatException;\n",
         "import java.util.IllegalFormatException;\n\n" + LOG_IMPORT.rstrip("\n") + "\n"),
        ("\t\tif (oldHandler instanceof BuiltinLogHandler) {\n\t\t\t((BuiltinLogHandler) oldHandler).replay(handler);\n\t\t}\n",
         "\t\tlong replayStart = StartupProfiler.begin();\n\n\t\tif (oldHandler instanceof BuiltinLogHandler) {\n\t\t\t((BuiltinLogHandler) oldHandler).replay(handler);\n\t\t}\n\n\t\tStartupProfiler.phase(\"log.replay\", replayStart);\n"),
        ("\t\tLog.handler = handler;\n\t\toldHandler.close();\n",
         "\t\tLog.handler = handler;\n\t\tlong closeStart = StartupProfiler.begin();\n\t\toldHandler.close();\n\t\tStartupProfiler.phase(\"log.close_old\", closeStart);\n"),
    ],
}


def apply_log(root: pathlib.Path) -> None:
    for rel, pairs in LOG_FILES.items():
        path = root / rel
        text = path.read_text(encoding="utf-8")
        for old, new in pairs:
            count = text.count(old)
            if count != 1:
                raise SystemExit(f"log anchor matched {count} times in {rel}: {old[:60]!r}")
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
    print("log handler probes applied")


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
    apply_game(root)
    apply_log(root)
    print("startup probes applied")


if __name__ == "__main__":
    apply(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))

