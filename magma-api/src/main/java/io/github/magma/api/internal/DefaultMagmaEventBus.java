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

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Function;

import io.github.magma.api.MagmaDispatchResult;
import io.github.magma.api.MagmaEvent;
import io.github.magma.api.MagmaEventBus;
import io.github.magma.api.MagmaEventListener;
import io.github.magma.api.MagmaLogger;
import io.github.magma.api.MagmaSubscription;

/**
 * Default {@link MagmaEventBus}. Not part of the public contract; use {@code Magma.getEventBus()}.
 *
 * <p>Listeners are kept per exact event class in copy-on-write lists. A dispatch iterates over a snapshot, so
 * subscribing or cancelling from inside a listener is safe.
 */
public final class DefaultMagmaEventBus implements MagmaEventBus {
	/** Maximum depth of nested dispatches on one thread. */
	public static final int MAX_DISPATCH_DEPTH = 16;

	private final Function<String, MagmaLogger> loggers;
	private final ConcurrentMap<Class<?>, CopyOnWriteArrayList<Registration>> listeners = new ConcurrentHashMap<>();
	private final ThreadLocal<int[]> depth = ThreadLocal.withInitial(() -> new int[1]);

	/**
	 * @param loggers resolves a logger by name; called when a listener fails, so the loader's logger is used
	 *                even if it becomes available after this bus was created
	 */
	public DefaultMagmaEventBus(Function<String, MagmaLogger> loggers) {
		this.loggers = Objects.requireNonNull(loggers, "loggers");
	}

	@Override
	public <E extends MagmaEvent> MagmaSubscription subscribe(Class<E> type, MagmaEventListener<? super E> listener) {
		Objects.requireNonNull(type, "type");
		Objects.requireNonNull(listener, "listener");

		Registration registration = new Registration(listener);
		listeners.computeIfAbsent(type, key -> new CopyOnWriteArrayList<Registration>()).add(registration);

		return new Handle(type, registration);
	}

	@Override
	public <E extends MagmaEvent> MagmaDispatchResult post(E event) {
		Objects.requireNonNull(event, "event");

		int[] level = depth.get();

		if (level[0] >= MAX_DISPATCH_DEPTH) {
			throw new IllegalStateException("Event dispatch nested deeper than " + MAX_DISPATCH_DEPTH
					+ " levels while posting " + event.getName());
		}

		CopyOnWriteArrayList<Registration> registered = listeners.get(event.getClass());

		if (registered == null || registered.isEmpty()) {
			return new MagmaDispatchResult(0, Collections.<Throwable>emptyList());
		}

		level[0]++;

		try {
			int delivered = 0;
			List<Throwable> failures = new ArrayList<>();

			for (Registration registration : registered) {
				if (!registration.active.get()) continue;

				try {
					invoke(registration.listener, event);
					delivered++;
				} catch (Exception e) {
					failures.add(e);
					loggers.apply("EventBus").error("Listener for event " + event.getName() + " failed", e);
				}
			}

			return new MagmaDispatchResult(delivered, failures);
		} finally {
			level[0]--;
		}
	}

	@SuppressWarnings("unchecked")
	private static void invoke(MagmaEventListener<?> listener, MagmaEvent event) throws Exception {
		// Safe: listeners are keyed by the exact class of the event they accept.
		((MagmaEventListener<MagmaEvent>) listener).onEvent(event);
	}

	private static final class Registration {
		private final MagmaEventListener<?> listener;
		private final AtomicBoolean active = new AtomicBoolean(true);

		Registration(MagmaEventListener<?> listener) {
			this.listener = listener;
		}
	}

	private final class Handle implements MagmaSubscription {
		private final Class<?> type;
		private final Registration registration;

		Handle(Class<?> type, Registration registration) {
			this.type = type;
			this.registration = registration;
		}

		@Override
		public void cancel() {
			if (registration.active.compareAndSet(true, false)) {
				CopyOnWriteArrayList<Registration> registered = listeners.get(type);

				if (registered != null) {
					registered.remove(registration);
				}
			}
		}

		@Override
		public boolean isActive() {
			return registration.active.get();
		}
	}
}
