/*
 * Copyright 2016 FabricMC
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

package io.github.magma.test.bench;

import java.lang.management.ManagementFactory;
import java.lang.management.MemoryMXBean;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.entrypoint.PreLaunchEntrypoint;

/**
 * Benchmark probe (Stage 9). Prints one line per phase with milliseconds since the start of the game JVM and the
 * heap in use at that moment. It changes no loader behaviour and is present in both the Magma and the upstream runs.
 *
 * <p>{@code BENCH: prelaunch ...} is reached after mod discovery, resolution and setup; {@code BENCH: client_init ...}
 * is reached after all preLaunch and client entrypoints that run before this one.
 */
public final class BenchmarkProbe implements PreLaunchEntrypoint, ClientModInitializer {
	@Override
	public void onPreLaunch() {
		report("prelaunch");
	}

	@Override
	public void onInitializeClient() {
		report("client_init");
	}

	private static void report(String phase) {
		long now = System.currentTimeMillis();
		long jvmStart = ManagementFactory.getRuntimeMXBean().getStartTime();
		MemoryMXBean memory = ManagementFactory.getMemoryMXBean();
		long heapUsedMb = memory.getHeapMemoryUsage().getUsed() / (1024L * 1024L);
		System.out.println("BENCH: " + phase + " since_jvm_start_ms=" + (now - jvmStart) + " heap_used_mb=" + heapUsedMb);
	}
}
