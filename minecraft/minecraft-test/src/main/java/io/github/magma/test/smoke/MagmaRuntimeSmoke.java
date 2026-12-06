/*
 * Copyright 2016 FabricMC
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package io.github.magma.test.smoke;

import java.util.ArrayList;
import java.util.List;

import io.github.magma.api.Magma;
import io.github.magma.api.MagmaEnvironment;
import io.github.magma.api.MagmaModInfo;
import io.github.magma.api.event.LoaderReadyEvent;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.entrypoint.PreLaunchEntrypoint;

/**
 * Runtime smoke test of the Magma API inside a real Minecraft client.
 *
 * <p>Uses only the public Magma API and Fabric's public entrypoint interfaces. It lives in the test module and is
 * never part of the Magma Core distribution. The {@code client} entrypoint checks everything recorded earlier and
 * throws if any check failed, so a broken integration fails the game launch instead of passing silently.
 */
public final class MagmaRuntimeSmoke implements PreLaunchEntrypoint, ClientModInitializer {
	static final String MARKER = "MAGMA_RUNTIME_SMOKE";
	private static final String OWN_MOD_ID = "minecraft-test";

	// Written on the launch thread only; read later on the same thread.
	private static boolean preLaunchRan;
	private static boolean availableAtPreLaunch;
	private static MagmaEnvironment environment;
	private static int readyEvents;
	private static boolean readyAfterPreLaunch;
	private static boolean readyWhileAvailable;
	private static boolean ownModListed;
	private static int readyModCount;

	@Override
	public void onPreLaunch() {
		preLaunchRan = true;
		availableAtPreLaunch = Magma.isAvailable();

		if (Magma.isAvailable()) {
			environment = Magma.getEnvironment();
		}

		// Registered first: it fails on purpose, so the second listener proves that a failing listener does not
		// stop the others. The failure is expected and is logged by the event bus.
		Magma.getEventBus().subscribe(LoaderReadyEvent.class, event -> {
			throw new IllegalStateException("intentional isolation probe failure");
		});
		Magma.getEventBus().subscribe(LoaderReadyEvent.class, MagmaRuntimeSmoke::onLoaderReady);
	}

	private static void onLoaderReady(LoaderReadyEvent event) {
		readyEvents++;
		readyAfterPreLaunch = preLaunchRan;
		readyWhileAvailable = Magma.isAvailable();

		List<MagmaModInfo> mods = event.getMods();
		readyModCount = mods.size();

		for (MagmaModInfo mod : mods) {
			if (OWN_MOD_ID.equals(mod.getId())) {
				ownModListed = true;
			}
		}
	}

	@Override
	public void onInitializeClient() {
		List<String> failures = new ArrayList<>();

		if (!preLaunchRan) {
			failures.add("preLaunch did not run");
		}

		if (!availableAtPreLaunch) {
			failures.add("Magma was not installed before preLaunch");
		}

		if (environment == null) {
			failures.add("MagmaEnvironment unavailable");
		} else if (environment.getType() != MagmaEnvironment.Type.CLIENT) {
			failures.add("environment is not CLIENT");
		}

		if (readyEvents != 1) {
			failures.add("LoaderReadyEvent delivered " + readyEvents + " times, expected 1");
		}

		if (!readyAfterPreLaunch) {
			failures.add("LoaderReadyEvent arrived before preLaunch");
		}

		if (!readyWhileAvailable) {
			failures.add("Magma was not available during LoaderReadyEvent");
		}

		if (!ownModListed) {
			failures.add("own mod missing from LoaderReadyEvent");
		}

		if (!Magma.getModInfo(OWN_MOD_ID).isPresent()) {
			failures.add("getModInfo did not find own mod");
		}

		// Magma must see exactly the mods that Fabric Loader loaded; a mismatch would mean the bridge is wrong.
		FabricLoader loader = FabricLoader.getInstance();
		int loaderMods = loader.getAllMods().size();

		if (Magma.getMods().size() != loaderMods) {
			failures.add("Magma sees " + Magma.getMods().size() + " mods, Fabric Loader has " + loaderMods);
		}

		// Ordinary Fabric API mods work next to Magma and are visible through its facade.
		if (!loader.isModLoaded("fabric-api")) {
			failures.add("fabric-api is not loaded");
		}

		if (!Magma.getModInfo("fabric-api").isPresent()) {
			failures.add("getModInfo did not find fabric-api");
		}

		long fabricModules = loader.getAllMods().stream()
				.filter(mod -> mod.getMetadata().getId().startsWith("fabric-"))
				.count();

		if (fabricModules < 2) {
			failures.add("expected several fabric-* modules, found " + fabricModules);
		}

		// magma-api is a library inside the loader, not a Fabric mod. Mods must not depend on it as a mod id.
		if (loader.getModContainer("magma-api").isPresent()) {
			failures.add("magma-api is listed as a Fabric mod");
		}

		if (readyModCount == 0) {
			failures.add("LoaderReadyEvent carried no mods");
		}

		if (!failures.isEmpty()) {
			throw new IllegalStateException(MARKER + ": FAILED " + failures);
		}

		Magma.getLogger("magma-smoke").info("%s: PASSED (events=%d, mods=%d, fabricModules=%d, environment=%s, development=%s)",
				MARKER, readyEvents, readyModCount, fabricModules, environment.getType(), environment.isDevelopment());
	}
}
