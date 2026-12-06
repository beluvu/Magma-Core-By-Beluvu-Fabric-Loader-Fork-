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

import java.lang.management.ManagementFactory;

/**
 * Startup phase profiler for Stage 10 (benchmark only).
 *
 * <p>Off by default. Enabled only by {@code -Dmagma.benchmark.startup=true}. When disabled, {@link #begin()},
 * {@link #phase} and {@link #marker} do nothing: {@link #begin()} does not read the clock, and nothing is printed.
 * When enabled, each phase prints one line {@code BENCH: loader phase=<name> duration_ns=<n>} measured with
 * {@link System#nanoTime()} (monotonic). Markers print the offset from the JVM start, as BenchmarkProbe does. The
 * profiler changes no loader state and creates no files.
 */
public final class StartupProfiler {
	/** Read once; the JIT removes the disabled branches. */
	public static final boolean ENABLED = Boolean.getBoolean("magma.benchmark.startup");

	private StartupProfiler() {
	}

	/** Returns the monotonic start time, or 0 when profiling is disabled (no clock read). */
	public static long begin() {
		return ENABLED ? System.nanoTime() : 0L;
	}

	/** Prints the duration of a phase that began at {@code startNanos} (from {@link #begin()}). */
	public static void phase(String name, long startNanos) {
		if (!ENABLED) return;

		long duration = System.nanoTime() - startNanos;
		System.out.println(format("phase=" + name + " duration_ns=" + duration));
	}

	/** Prints the time since the JVM started, at the moment of the call. */
	public static void marker(String name) {
		if (!ENABLED) return;

		long sinceJvmStart = System.currentTimeMillis() - ManagementFactory.getRuntimeMXBean().getStartTime();
		System.out.println(format("marker=" + name + " since_jvm_start_ms=" + sinceJvmStart));
	}

	static String format(String body) {
		return "BENCH: loader " + body;
	}
}
