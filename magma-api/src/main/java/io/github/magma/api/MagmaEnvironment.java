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

import java.nio.file.Path;
import java.util.Objects;

/**
 * Immutable snapshot of the environment the loader runs in.
 */
public final class MagmaEnvironment {
	/**
	 * The side the game runs on. Deliberately independent of Fabric's {@code EnvType}.
	 */
	public enum Type {
		CLIENT,
		SERVER
	}

	private final Type type;
	private final boolean development;
	private final Path gameDirectory;
	private final String loaderVersion;

	public MagmaEnvironment(Type type, boolean development, Path gameDirectory, String loaderVersion) {
		this.type = Objects.requireNonNull(type, "type");
		this.development = development;
		this.gameDirectory = Objects.requireNonNull(gameDirectory, "gameDirectory");
		this.loaderVersion = Objects.requireNonNull(loaderVersion, "loaderVersion");
	}

	public Type getType() {
		return type;
	}

	/**
	 * @return true when running from a development setup (remapped classpath, IDE launch)
	 */
	public boolean isDevelopment() {
		return development;
	}

	public Path getGameDirectory() {
		return gameDirectory;
	}

	/**
	 * @return the version of the loader core this environment belongs to
	 */
	public String getLoaderVersion() {
		return loaderVersion;
	}

	@Override
	public String toString() {
		return "MagmaEnvironment{type=" + type + ", development=" + development + ", loaderVersion=" + loaderVersion + "}";
	}
}
