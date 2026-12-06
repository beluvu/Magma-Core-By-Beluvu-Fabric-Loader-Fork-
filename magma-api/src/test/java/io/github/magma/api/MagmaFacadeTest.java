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

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.List;
import java.util.Optional;

import org.junit.jupiter.api.MethodOrderer;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestMethodOrder;
import io.github.magma.api.spi.MagmaProvider;

/**
 * The facade keeps process-wide state: a provider can be installed only once. The tests therefore run in a
 * fixed order. The "not installed" checks run first, then installation, then the "already installed" check.
 */
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
class MagmaFacadeTest {
	private static final MagmaModInfo EXAMPLE = new MagmaModInfo("example", "Example", "1.2.3", "demo");
	private static final List<String> LOGGER_NAMES = new ArrayList<>();

	@Test
	@Order(1)
	void behavesSafelyWhenNotInstalled() {
		assertFalse(Magma.isAvailable());
		assertFalse(Magma.getModInfo("example").isPresent());
		assertTrue(Magma.getMods().isEmpty());

		assertThrows(IllegalStateException.class, Magma::getEnvironment);
		assertNotNull(Magma.getLogger("fallback"));
		assertNotNull(Magma.getEventBus());
	}

	@Test
	@Order(1)
	void fallbackEventBusStillDispatches() {
		List<String> calls = new ArrayList<>();
		MagmaSubscription subscription = Magma.getEventBus().subscribe(Ping.class, e -> calls.add("ping"));

		Magma.getEventBus().post(new Ping());
		subscription.cancel();
		Magma.getEventBus().post(new Ping());

		assertEquals(Arrays.asList("ping"), calls);
	}

	@Test
	@Order(2)
	void installedProviderAnswersQueries() {
		Magma.install(new StubProvider());

		assertTrue(Magma.isAvailable());
		assertEquals(Optional.of(EXAMPLE), Magma.getModInfo("example"));
		assertFalse(Magma.getModInfo("missing").isPresent());
		assertEquals(Arrays.asList(EXAMPLE), Magma.getMods());

		MagmaEnvironment env = Magma.getEnvironment();
		assertEquals(MagmaEnvironment.Type.SERVER, env.getType());
		assertTrue(env.isDevelopment());
		assertEquals("0.20.1", env.getLoaderVersion());

		Magma.getLogger("from-test").info("hello");
		assertEquals(Arrays.asList("from-test"), LOGGER_NAMES);
	}

	@Test
	@Order(3)
	void providerCanBeInstalledOnlyOnce() {
		assertThrows(IllegalStateException.class, () -> Magma.install(new StubProvider()));
	}

	@Test
	@Order(3)
	void modInfoEqualityUsesIdAndVersion() {
		MagmaModInfo a = new MagmaModInfo("m", "Name A", "1.0", "x");
		MagmaModInfo b = new MagmaModInfo("m", "Name B", "1.0", "y");
		MagmaModInfo c = new MagmaModInfo("m", "Name A", "2.0", "x");

		assertEquals(a, b);
		assertEquals(a.hashCode(), b.hashCode());
		assertFalse(a.equals(c));
	}

	@Test
	@Order(3)
	void modInfoRejectsNulls() {
		assertThrows(NullPointerException.class, () -> new MagmaModInfo(null, "n", "v", "d"));
		assertThrows(NullPointerException.class, () -> new MagmaModInfo("i", null, "v", "d"));
		assertThrows(NullPointerException.class, () -> new MagmaModInfo("i", "n", null, "d"));
		assertThrows(NullPointerException.class, () -> new MagmaModInfo("i", "n", "v", null));
	}

	@Test
	@Order(3)
	void environmentRejectsNulls() {
		assertThrows(NullPointerException.class,
				() -> new MagmaEnvironment(null, false, Paths.get("."), "v"));
		assertThrows(NullPointerException.class,
				() -> new MagmaEnvironment(MagmaEnvironment.Type.CLIENT, false, null, "v"));
	}

	static final class Ping implements MagmaEvent {
	}

	static final class StubProvider implements MagmaProvider {
		@Override
		public Optional<MagmaModInfo> getModInfo(String id) {
			return EXAMPLE.getId().equals(id) ? Optional.of(EXAMPLE) : Optional.<MagmaModInfo>empty();
		}

		@Override
		public Collection<MagmaModInfo> getMods() {
			return Arrays.asList(EXAMPLE);
		}

		@Override
		public MagmaEnvironment getEnvironment() {
			return new MagmaEnvironment(MagmaEnvironment.Type.SERVER, true, Paths.get("."), "0.20.1");
		}

		@Override
		public MagmaLogger getLogger(String name) {
			LOGGER_NAMES.add(name);
			return new MagmaLogger() {
				@Override
				public void debug(String format, Object... args) {
				}

				@Override
				public void info(String format, Object... args) {
				}

				@Override
				public void warn(String format, Object... args) {
				}

				@Override
				public void error(String format, Object... args) {
				}

				@Override
				public void error(String message, Throwable throwable) {
				}
			};
		}
	}
}
