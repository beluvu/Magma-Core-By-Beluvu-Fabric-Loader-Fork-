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

package io.github.magma.api.internal;

import java.util.logging.Level;
import java.util.logging.Logger;

import io.github.magma.api.MagmaLogger;

/**
 * Fallback logger used when Magma Core is not running. Not part of the public contract.
 */
public final class JulMagmaLogger implements MagmaLogger {
	private final Logger logger;

	private JulMagmaLogger(Logger logger) {
		this.logger = logger;
	}

	public static MagmaLogger forName(String name) {
		return new JulMagmaLogger(Logger.getLogger("Magma/" + name));
	}

	@Override
	public void debug(String format, Object... args) {
		logger.log(Level.FINE, format(format, args));
	}

	@Override
	public void info(String format, Object... args) {
		logger.log(Level.INFO, format(format, args));
	}

	@Override
	public void warn(String format, Object... args) {
		logger.log(Level.WARNING, format(format, args));
	}

	@Override
	public void error(String format, Object... args) {
		logger.log(Level.SEVERE, format(format, args));
	}

	@Override
	public void error(String message, Throwable throwable) {
		logger.log(Level.SEVERE, message, throwable);
	}

	private static String format(String format, Object... args) {
		return args == null || args.length == 0 ? format : String.format(format, args);
	}
}
