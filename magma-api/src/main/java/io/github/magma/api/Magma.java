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

package io.github.magma.api;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.List;
import java.util.Objects;
import java.util.Optional;

import io.github.magma.api.internal.DefaultMagmaEventBus;
import io.github.magma.api.internal.JulMagmaLogger;
import io.github.magma.api.spi.MagmaProvider;

/**
 * Entry point of the Magma API.
 *
 * <p>The API works in two modes:
 * <ul>
 *   <li><b>Running on Magma Core:</b> {@link #isAvailable()} is true, and mod, environment and logging queries
 *   are answered by the loader.</li>
 *   <li><b>Anywhere else</b> (Fabric Loader, a plain JVM, unit tests): {@link #isAvailable()} is false. Mod
 *   queries return empty results, {@link #getEnvironment()} throws, logging goes to {@code java.util.logging},
 *   and the event bus works normally.</li>
 * </ul>
 *
 * <p>A mod that requires Magma Core should check {@link #isAvailable()} and fail or degrade explicitly.
 */
public final class Magma {
	private static final Object INSTALL_LOCK = new Object();
	private static volatile MagmaProvider provider;
	private static final MagmaEventBus EVENT_BUS = new DefaultMagmaEventBus(Magma::getLogger);

	private Magma() {
	}

	/**
	 * @return true if this JVM runs on Magma Core
	 */
	public static boolean isAvailable() {
		return provider != null;
	}

	/**
	 * Installs the loader's implementation. Intended for the loader only; mods must not call this.
	 *
	 * @throws IllegalStateException if a provider is already installed
	 */
	public static void install(MagmaProvider newProvider) {
		Objects.requireNonNull(newProvider, "provider");

		synchronized (INSTALL_LOCK) {
			if (provider != null) {
				throw new IllegalStateException("A Magma provider is already installed");
			}

			provider = newProvider;
		}
	}

	/**
	 * @return information about a loaded mod, or empty if the mod is not loaded or Magma Core is not running
	 */
	public static Optional<MagmaModInfo> getModInfo(String id) {
		Objects.requireNonNull(id, "id");

		MagmaProvider p = provider;
		return p == null ? Optional.<MagmaModInfo>empty() : p.getModInfo(id);
	}

	/**
	 * @return all loaded mods; empty if Magma Core is not running
	 */
	public static List<MagmaModInfo> getMods() {
		MagmaProvider p = provider;
		if (p == null) return Collections.emptyList();

		Collection<MagmaModInfo> mods = p.getMods();
		return Collections.unmodifiableList(new ArrayList<>(mods));
	}

	/**
	 * @throws IllegalStateException if Magma Core is not running
	 */
	public static MagmaEnvironment getEnvironment() {
		MagmaProvider p = provider;
		if (p == null) throw new IllegalStateException("Magma Core is not running; check Magma.isAvailable() first");

		return p.getEnvironment();
	}

	/**
	 * @param name a short name for the logger, for example the mod id; prefixed in the output
	 */
	public static MagmaLogger getLogger(String name) {
		Objects.requireNonNull(name, "name");

		MagmaProvider p = provider;
		return p == null ? JulMagmaLogger.forName(name) : p.getLogger(name);
	}

	/**
	 * @return the process-wide event bus; works whether or not Magma Core is running
	 */
	public static MagmaEventBus getEventBus() {
		return EVENT_BUS;
	}
}
