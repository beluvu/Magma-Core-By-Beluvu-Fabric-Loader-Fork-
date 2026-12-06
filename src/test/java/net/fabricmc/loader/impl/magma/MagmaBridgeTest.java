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

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Assertions;
import org.junit.jupiter.api.Test;

import io.github.magma.api.Magma;

public class MagmaBridgeTest {
	@Test
	public void testLoaderReadyIsClaimedOnce() {
		Assertions.assertTrue(MagmaBridge.claimLoaderReady());
		Assertions.assertFalse(MagmaBridge.claimLoaderReady());
		Assertions.assertFalse(MagmaBridge.claimLoaderReady());
	}

	@Test
	public void testConcurrentInstallDoesNotThrow() throws Exception {
		// Several threads race to install the bridge; exactly one installs, none may fail
		int threads = 8;
		ExecutorService pool = Executors.newFixedThreadPool(threads);
		CountDownLatch start = new CountDownLatch(1);
		List<Future<?>> futures = new ArrayList<>();

		try {
			for (int i = 0; i < threads; i++) {
				futures.add(pool.submit(() -> {
					start.await();
					MagmaBridge.install();
					return null;
				}));
			}

			start.countDown();

			for (Future<?> future : futures) {
				future.get(30, TimeUnit.SECONDS);
			}
		} finally {
			pool.shutdownNow();
		}

		Assertions.assertTrue(Magma.isAvailable());
	}

	@Test
	public void testInstallIsIdempotent() {
		MagmaBridge.install();
		MagmaBridge.install();
		Assertions.assertTrue(Magma.isAvailable());
	}
}
