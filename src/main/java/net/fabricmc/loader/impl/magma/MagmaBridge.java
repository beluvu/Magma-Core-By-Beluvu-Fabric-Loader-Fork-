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

package net.fabricmc.loader.impl.magma;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicBoolean;

import io.github.magma.api.Magma;
import io.github.magma.api.MagmaEnvironment;
import io.github.magma.api.MagmaLogger;
import io.github.magma.api.MagmaModInfo;
import io.github.magma.api.event.LoaderReadyEvent;
import io.github.magma.api.spi.MagmaProvider;

import net.fabricmc.api.EnvType;
import net.fabricmc.loader.api.ModContainer;
import net.fabricmc.loader.api.metadata.ModMetadata;
import net.fabricmc.loader.impl.FabricLoaderImpl;
import net.fabricmc.loader.impl.util.log.Log;
import net.fabricmc.loader.impl.util.log.LogCategory;

/**
 * Connects the Magma API to the running loader. Internal to Magma Core.
 *
 * <p>Every query is answered from {@link FabricLoaderImpl} at call time, so the bridge holds no state of its
 * own and does not change how mods are discovered, resolved or loaded.
 */
public final class MagmaBridge implements MagmaProvider {
	private MagmaBridge() {
	}

	private static final Object INSTALL_LOCK = new Object();
	private static final AtomicBoolean READY_FIRED = new AtomicBoolean(false);

	/**
	 * Installs the bridge. Safe to call more than once and from several threads; only the first call has an effect.
	 */
	public static void install() {
		synchronized (INSTALL_LOCK) {
			if (!Magma.isAvailable()) {
				Magma.install(new MagmaBridge());
			}
		}
	}

	/**
	 * Posts {@link LoaderReadyEvent}. Called by {@code Knot} after all {@code preLaunch} entrypoints ran.
	 * Only the first call posts the event. Listener failures are isolated by the bus and logged there;
	 * they never stop the game from starting.
	 */
	public static void fireLoaderReady() {
		if (!claimLoaderReady()) {
			return;
		}

		Magma.getEventBus().post(new LoaderReadyEvent(modInfos()));
	}

	/**
	 * Marks the loader-ready event as sent.
	 *
	 * @return true for the first caller only
	 */
	static boolean claimLoaderReady() {
		return READY_FIRED.compareAndSet(false, true);
	}

	@Override
	public Optional<MagmaModInfo> getModInfo(String id) {
		return FabricLoaderImpl.INSTANCE.getModContainer(id).map(MagmaBridge::toInfo);
	}

	@Override
	public Collection<MagmaModInfo> getMods() {
		return modInfos();
	}

	@Override
	public MagmaEnvironment getEnvironment() {
		EnvType type = FabricLoaderImpl.INSTANCE.getEnvironmentType();
		MagmaEnvironment.Type magmaType = type == EnvType.SERVER ? MagmaEnvironment.Type.SERVER : MagmaEnvironment.Type.CLIENT;

		return new MagmaEnvironment(
				magmaType,
				FabricLoaderImpl.INSTANCE.isDevelopmentEnvironment(),
				FabricLoaderImpl.INSTANCE.getGameDir(),
				FabricLoaderImpl.VERSION);
	}

	@Override
	public MagmaLogger getLogger(String name) {
		return new LoaderLogger(name);
	}

	private static List<MagmaModInfo> modInfos() {
		List<MagmaModInfo> result = new ArrayList<>();

		for (ModContainer mod : FabricLoaderImpl.INSTANCE.getAllMods()) {
			result.add(toInfo(mod));
		}

		return result;
	}

	private static MagmaModInfo toInfo(ModContainer mod) {
		ModMetadata metadata = mod.getMetadata();
		String description = metadata.getDescription();

		return new MagmaModInfo(
				metadata.getId(),
				nonNull(metadata.getName(), metadata.getId()),
				metadata.getVersion().getFriendlyString(),
				nonNull(description, ""));
	}

	private static String nonNull(String value, String fallback) {
		return value == null ? fallback : value;
	}

	/**
	 * Writes to the loader's log, prefixing messages with the logger name.
	 */
	private static final class LoaderLogger implements MagmaLogger {
		private final String name;

		LoaderLogger(String name) {
			this.name = name;
		}

		@Override
		public void debug(String format, Object... args) {
			Log.debug(LogCategory.GENERAL, "[%s] %s", name, format(format, args));
		}

		@Override
		public void info(String format, Object... args) {
			Log.info(LogCategory.GENERAL, "[%s] %s", name, format(format, args));
		}

		@Override
		public void warn(String format, Object... args) {
			Log.warn(LogCategory.GENERAL, "[%s] %s", name, format(format, args));
		}

		@Override
		public void error(String format, Object... args) {
			Log.error(LogCategory.GENERAL, "[%s] %s", name, format(format, args));
		}

		private static String format(String format, Object... args) {
			return args == null || args.length == 0 ? format : String.format(format, args);
		}

		@Override
		public void error(String message, Throwable throwable) {
			Log.error(LogCategory.GENERAL, "[" + name + "] " + message, throwable);
		}
	}
}
