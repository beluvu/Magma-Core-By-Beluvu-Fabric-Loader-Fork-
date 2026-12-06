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
 * Handle returned by {@link MagmaEventBus#subscribe}. Used to remove the listener.
 */
public interface MagmaSubscription {
	/**
	 * Removes the listener. Calling this more than once has no further effect.
	 *
	 * <p>If cancelled during a dispatch, the listener is skipped in that dispatch unless it has already been called.
	 */
	void cancel();

	/**
	 * @return true until {@link #cancel()} has been called
	 */
	boolean isActive();
}
