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
 * A handler for events of type {@code E}.
 *
 * <p>Exceptions thrown from a listener are caught by the bus and reported in the {@link MagmaDispatchResult};
 * they do not prevent other listeners from running.
 *
 * @param <E> the event type
 */
@FunctionalInterface
public interface MagmaEventListener<E extends MagmaEvent> {
	void onEvent(E event) throws Exception;
}
