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

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;

/**
 * Outcome of {@link MagmaEventBus#post(MagmaEvent)}.
 */
public final class MagmaDispatchResult {
	private final int delivered;
	private final List<Throwable> failures;

	public MagmaDispatchResult(int delivered, List<Throwable> failures) {
		this.delivered = delivered;
		this.failures = Collections.unmodifiableList(new ArrayList<>(Objects.requireNonNull(failures, "failures")));
	}

	/**
	 * @return the number of listeners that were called without throwing
	 */
	public int getDelivered() {
		return delivered;
	}

	/**
	 * @return exceptions thrown by listeners, in invocation order; empty if all listeners succeeded
	 */
	public List<Throwable> getFailures() {
		return failures;
	}

	public boolean isSuccessful() {
		return failures.isEmpty();
	}

	@Override
	public String toString() {
		return "MagmaDispatchResult{delivered=" + delivered + ", failures=" + failures.size() + "}";
	}
}
