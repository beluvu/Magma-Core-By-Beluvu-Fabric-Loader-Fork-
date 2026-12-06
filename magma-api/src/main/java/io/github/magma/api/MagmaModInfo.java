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

import java.util.Objects;

/**
 * Immutable information about a loaded mod. Obtained from {@link Magma#getModInfo(String)}.
 */
public final class MagmaModInfo {
	private final String id;
	private final String name;
	private final String version;
	private final String description;

	public MagmaModInfo(String id, String name, String version, String description) {
		this.id = Objects.requireNonNull(id, "id");
		this.name = Objects.requireNonNull(name, "name");
		this.version = Objects.requireNonNull(version, "version");
		this.description = Objects.requireNonNull(description, "description");
	}

	public String getId() {
		return id;
	}

	public String getName() {
		return name;
	}

	public String getVersion() {
		return version;
	}

	/**
	 * @return the description from the mod metadata, or an empty string if none is declared
	 */
	public String getDescription() {
		return description;
	}

	/**
	 * Two infos are equal when they describe the same mod id and version.
	 */
	@Override
	public boolean equals(Object o) {
		if (this == o) return true;
		if (!(o instanceof MagmaModInfo)) return false;

		MagmaModInfo that = (MagmaModInfo) o;
		return id.equals(that.id) && version.equals(that.version);
	}

	@Override
	public int hashCode() {
		return Objects.hash(id, version);
	}

	@Override
	public String toString() {
		return id + "@" + version;
	}
}
