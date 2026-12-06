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

/**
 * Logging interface for mods. Messages use {@link String#format} placeholders.
 *
 * <p>Obtain one with {@link Magma#getLogger(String)}. The output goes to the loader's log when Magma Core is
 * running, and to {@code java.util.logging} otherwise.
 */
public interface MagmaLogger {
	void debug(String format, Object... args);

	void info(String format, Object... args);

	void warn(String format, Object... args);

	void error(String format, Object... args);

	/**
	 * Logs an error message together with its exception.
	 */
	void error(String message, Throwable throwable);
}
