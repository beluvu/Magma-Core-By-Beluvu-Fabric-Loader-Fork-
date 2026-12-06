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
 * Registers listeners and dispatches events.
 *
 * <p><b>Ordering:</b> for one event class, listeners are called in the order they were subscribed.
 *
 * <p><b>Snapshot:</b> a dispatch uses the listeners registered when it starts. Listeners subscribed during a
 * dispatch are called from the next dispatch onwards. A listener cancelled during a dispatch is not called
 * afterwards in that dispatch.
 *
 * <p><b>Failures:</b> exceptions from listeners are isolated and reported in {@link MagmaDispatchResult}.
 * {@link Error}s are not caught and propagate to the caller.
 *
 * <p><b>Re-entrancy:</b> a listener may post another event. Nesting deeper than
 * 16 levels is rejected with an {@link IllegalStateException}, which stops accidental infinite loops.
 *
 * <p>Thread-safe. Concurrent subscribe, cancel and post calls are allowed.
 */
public interface MagmaEventBus {
	/**
	 * Subscribes a listener to events of exactly the given type.
	 *
	 * @throws NullPointerException if any argument is null
	 */
	<E extends MagmaEvent> MagmaSubscription subscribe(Class<E> type, MagmaEventListener<? super E> listener);

	/**
	 * Dispatches an event to all listeners of its exact class.
	 *
	 * @throws NullPointerException  if the event is null
	 * @throws IllegalStateException if dispatches are nested too deeply
	 */
	<E extends MagmaEvent> MagmaDispatchResult post(E event);
}
