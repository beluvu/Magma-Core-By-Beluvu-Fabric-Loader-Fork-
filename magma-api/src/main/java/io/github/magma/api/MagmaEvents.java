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

import io.github.magma.api.internal.DefaultMagmaEventBus;

/**
 * Helpers for the event system.
 *
 * <p>Use {@link Magma#getEventBus()} for the shared bus. {@link #createBus()} makes an isolated bus, which is
 * useful for tests and for components that must not receive events from other parts of the process.
 */
public final class MagmaEvents {
	private MagmaEvents() {
	}

	/**
	 * @return a new, empty bus that is independent of the shared bus
	 */
	public static MagmaEventBus createBus() {
		return new DefaultMagmaEventBus(Magma::getLogger);
	}
}
