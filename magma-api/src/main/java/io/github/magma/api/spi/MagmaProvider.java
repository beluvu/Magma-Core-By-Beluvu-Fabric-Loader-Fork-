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

package io.github.magma.api.spi;

import java.util.Collection;
import java.util.Optional;

import io.github.magma.api.MagmaEnvironment;
import io.github.magma.api.MagmaLogger;
import io.github.magma.api.MagmaModInfo;

/**
 * Implemented by the loader and installed once through {@link io.github.magma.api.Magma#install}.
 *
 * <p>Mods do not implement this interface. It is the seam between the API and the running loader.
 */
public interface MagmaProvider {
	Optional<MagmaModInfo> getModInfo(String id);

	Collection<MagmaModInfo> getMods();

	MagmaEnvironment getEnvironment();

	MagmaLogger getLogger(String name);
}
