/*
 * Copyright (c) the Magma Core contributors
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

package io.github.magma.test.thirdparty;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.ModContainer;

/**
 * Checks that real third-party Fabric mods were loaded as published: the exact version, license,
 * dependencies and entrypoints. Each mod gets one line in the log, {@code THIRD_PARTY: <id>@<version> PASSED}
 * or {@code FAILED}. Uses only Fabric Loader API, so it runs with or without Magma Core.
 */
public final class ThirdPartyCheck implements ClientModInitializer {
	private static final List<ThirdPartyMod> MODS = Arrays.asList(
			new ThirdPartyMod("modmenu", "7.2.2", "MIT", "modmenu",
					"fabric-resource-loader-v0", "fabric-screen-api-v1", "fabric-key-binding-api-v1", "fabric-lifecycle-events-v1"),
			new ThirdPartyMod("fabric-language-kotlin", "1.10.20+kotlin.1.9.24", "Apache-2.0", null,
					"fabricloader"));

	@Override
	public void onInitializeClient() {
		FabricLoader loader = FabricLoader.getInstance();
		List<String> failed = new ArrayList<>();

		for (ThirdPartyMod expected : MODS) {
			List<String> problems = check(loader, expected);
			String name = expected.id + "@" + expected.version;

			if (problems.isEmpty()) {
				System.out.println("THIRD_PARTY: " + name + " PASSED");
			} else {
				System.out.println("THIRD_PARTY: " + name + " FAILED " + problems);
				failed.add(name + " " + problems);
			}
		}

		if (!failed.isEmpty()) {
			throw new IllegalStateException("THIRD_PARTY: FAILED " + failed);
		}
	}

	private static List<String> check(FabricLoader loader, ThirdPartyMod expected) {
		List<String> problems = new ArrayList<>();
		ModContainer container = loader.getModContainer(expected.id).orElse(null);

		if (container == null) {
			problems.add("not loaded");
			return problems;
		}

		if (!expected.version.equals(container.getMetadata().getVersion().getFriendlyString())) {
			problems.add("version is " + container.getMetadata().getVersion().getFriendlyString());
		}

		if (!container.getMetadata().getLicense().contains(expected.license)) {
			problems.add("license is " + container.getMetadata().getLicense());
		}

		for (String dependency : expected.dependencies) {
			if (!loader.isModLoaded(dependency)) {
				problems.add("dependency not loaded: " + dependency);
			}
		}

		if (expected.entrypointKey != null && loader.getEntrypointContainers(expected.entrypointKey, Object.class).isEmpty()) {
			problems.add("no '" + expected.entrypointKey + "' entrypoint");
		}

		return problems;
	}

	private static final class ThirdPartyMod {
		final String id;
		final String version;
		final String license;
		final String entrypointKey;
		final List<String> dependencies;

		ThirdPartyMod(String id, String version, String license, String entrypointKey, String... dependencies) {
			this.id = id;
			this.version = version;
			this.license = license;
			this.entrypointKey = entrypointKey;
			this.dependencies = Arrays.asList(dependencies);
		}
	}
}
