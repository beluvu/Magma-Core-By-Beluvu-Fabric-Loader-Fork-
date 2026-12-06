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

import net.fabricmc.loader.impl.util.log.Log;
import net.fabricmc.loader.impl.util.log.LogCategory;

/**
 * Loader entry points for Magma. They never stop Fabric Loader from starting: if the Magma API is missing
 * or cannot be linked, the loader logs a warning and continues as plain Fabric Loader.
 *
 * <p>This class must not reference Magma types itself. Those references live in {@link MagmaBridge}; this
 * class catches the {@link LinkageError} that a missing {@code magma-api} causes at the call site.
 */
public final class MagmaIntegration {
	private MagmaIntegration() {
	}

	/**
	 * Installs the Magma bridge.
	 *
	 * @return true if the bridge is installed, false if the Magma API could not be linked
	 */
	public static boolean installBridge() {
		try {
			MagmaBridge.install();
			return true;
		} catch (LinkageError e) {
			Log.warn(LogCategory.GENERAL, "Magma API is unavailable, continuing as Fabric Loader: %s", e);
			return false;
		}
	}

	/**
	 * Posts the loader-ready event. Failures to link the Magma API are logged and ignored.
	 */
	public static void fireLoaderReady() {
		try {
			MagmaBridge.fireLoaderReady();
		} catch (LinkageError e) {
			Log.warn(LogCategory.GENERAL, "Magma API is unavailable, LoaderReadyEvent was not sent: %s", e);
		}
	}
}
