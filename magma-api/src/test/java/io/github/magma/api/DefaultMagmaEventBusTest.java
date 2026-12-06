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

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import org.junit.jupiter.api.Test;
import io.github.magma.api.event.LoaderReadyEvent;
import io.github.magma.api.internal.DefaultMagmaEventBus;

class DefaultMagmaEventBusTest {
	static final class PingEvent implements MagmaEvent {
	}

	static class BaseEvent implements MagmaEvent {
	}

	static final class DerivedEvent extends BaseEvent {
	}

	@Test
	void deliversEventToSubscriber() {
		MagmaEventBus bus = MagmaEvents.createBus();
		List<PingEvent> received = new ArrayList<>();

		bus.subscribe(PingEvent.class, received::add);
		PingEvent event = new PingEvent();
		MagmaDispatchResult result = bus.post(event);

		assertEquals(1, received.size());
		assertTrue(received.get(0) == event);
		assertEquals(1, result.getDelivered());
		assertTrue(result.isSuccessful());
	}

	@Test
	void postWithoutListenersDeliversNothing() {
		MagmaDispatchResult result = MagmaEvents.createBus().post(new PingEvent());

		assertEquals(0, result.getDelivered());
		assertTrue(result.getFailures().isEmpty());
	}

	@Test
	void callsSeveralListenersInSubscriptionOrder() {
		MagmaEventBus bus = MagmaEvents.createBus();
		List<String> calls = new ArrayList<>();

		bus.subscribe(PingEvent.class, e -> calls.add("first"));
		bus.subscribe(PingEvent.class, e -> calls.add("second"));
		bus.subscribe(PingEvent.class, e -> calls.add("third"));
		MagmaDispatchResult result = bus.post(new PingEvent());

		assertEquals(Arrays.asList("first", "second", "third"), calls);
		assertEquals(3, result.getDelivered());
	}

	@Test
	void cancelRemovesListener() {
		MagmaEventBus bus = MagmaEvents.createBus();
		List<PingEvent> received = new ArrayList<>();

		MagmaSubscription subscription = bus.subscribe(PingEvent.class, received::add);
		assertTrue(subscription.isActive());

		subscription.cancel();
		assertFalse(subscription.isActive());
		bus.post(new PingEvent());

		assertTrue(received.isEmpty());
	}

	@Test
	void cancelIsIdempotentAndDoesNotAffectOtherListeners() {
		MagmaEventBus bus = MagmaEvents.createBus();
		List<String> calls = new ArrayList<>();

		MagmaSubscription first = bus.subscribe(PingEvent.class, e -> calls.add("first"));
		bus.subscribe(PingEvent.class, e -> calls.add("second"));

		first.cancel();
		first.cancel();
		bus.post(new PingEvent());

		assertEquals(Arrays.asList("second"), calls);
	}

	@Test
	void failingListenerDoesNotStopOthersAndIsReported() {
		MagmaEventBus bus = MagmaEvents.createBus();
		List<String> calls = new ArrayList<>();
		IllegalStateException boom = new IllegalStateException("boom");

		bus.subscribe(PingEvent.class, e -> calls.add("before"));
		bus.subscribe(PingEvent.class, e -> {
			throw boom;
		});
		bus.subscribe(PingEvent.class, e -> calls.add("after"));

		MagmaDispatchResult result = bus.post(new PingEvent());

		assertEquals(Arrays.asList("before", "after"), calls);
		assertEquals(2, result.getDelivered());
		assertEquals(1, result.getFailures().size());
		assertTrue(result.getFailures().get(0) == boom);
		assertFalse(result.isSuccessful());
	}

	@Test
	void checkedExceptionFromListenerIsReported() {
		MagmaEventBus bus = MagmaEvents.createBus();

		bus.subscribe(PingEvent.class, e -> {
			throw new Exception("checked");
		});
		MagmaDispatchResult result = bus.post(new PingEvent());

		assertEquals(0, result.getDelivered());
		assertEquals("checked", result.getFailures().get(0).getMessage());
	}

	@Test
	void errorsFromListenersPropagate() {
		MagmaEventBus bus = MagmaEvents.createBus();

		bus.subscribe(PingEvent.class, e -> {
			throw new AssertionError("fatal");
		});

		assertThrows(AssertionError.class, () -> bus.post(new PingEvent()));
	}

	@Test
	void dispatchesByExactClassOnly() {
		MagmaEventBus bus = MagmaEvents.createBus();
		List<String> calls = new ArrayList<>();

		bus.subscribe(BaseEvent.class, e -> calls.add("base"));
		bus.subscribe(DerivedEvent.class, e -> calls.add("derived"));

		bus.post(new DerivedEvent());
		bus.post(new BaseEvent());

		assertEquals(Arrays.asList("derived", "base"), calls);
	}

	@Test
	void cancelDuringDispatchSkipsCancelledListener() {
		MagmaEventBus bus = MagmaEvents.createBus();
		List<String> calls = new ArrayList<>();
		MagmaSubscription[] second = new MagmaSubscription[1];

		bus.subscribe(PingEvent.class, e -> {
			calls.add("first");
			second[0].cancel();
		});
		second[0] = bus.subscribe(PingEvent.class, e -> calls.add("second"));

		bus.post(new PingEvent());
		assertEquals(Arrays.asList("first"), calls);
	}

	@Test
	void subscribeDuringDispatchTakesEffectFromNextDispatch() {
		MagmaEventBus bus = MagmaEvents.createBus();
		List<String> calls = new ArrayList<>();

		bus.subscribe(PingEvent.class, e -> {
			calls.add("outer");
			bus.subscribe(PingEvent.class, x -> calls.add("late"));
		});

		bus.post(new PingEvent());
		assertEquals(Arrays.asList("outer"), calls);

		bus.post(new PingEvent());
		assertEquals(Arrays.asList("outer", "outer", "late"), calls);
	}

	@Test
	void nestedPostsAreAllowedUpToTheDepthLimit() {
		MagmaEventBus bus = MagmaEvents.createBus();
		int[] depth = {0};

		bus.subscribe(PingEvent.class, e -> {
			depth[0]++;
			if (depth[0] < 3) bus.post(new PingEvent());
		});

		MagmaDispatchResult result = bus.post(new PingEvent());

		assertEquals(3, depth[0]);
		assertTrue(result.isSuccessful());
	}

	@Test
	void runawayRecursionIsStoppedAtTheDepthLimit() {
		MagmaEventBus bus = MagmaEvents.createBus();
		int[] calls = {0};

		bus.subscribe(PingEvent.class, e -> {
			calls[0]++;
			bus.post(new PingEvent());
		});

		bus.post(new PingEvent());

		assertEquals(DefaultMagmaEventBus.MAX_DISPATCH_DEPTH, calls[0]);
	}

	@Test
	void depthCounterDoesNotLeakAfterFailures() {
		MagmaEventBus bus = MagmaEvents.createBus();
		int[] nested = {0};

		bus.subscribe(PingEvent.class, e -> {
			throw new RuntimeException("fail");
		});

		for (int i = 0; i < DefaultMagmaEventBus.MAX_DISPATCH_DEPTH + 2; i++) {
			assertEquals(1, bus.post(new PingEvent()).getFailures().size());
		}

		bus.subscribe(BaseEvent.class, e -> nested[0]++);
		bus.subscribe(DerivedEvent.class, e -> bus.post(new BaseEvent()));

		// A nested dispatch must still work after many top-level failures.
		bus.post(new DerivedEvent());

		assertEquals(1, nested[0]);
	}

	@Test
	void rejectsNullArguments() {
		MagmaEventBus bus = MagmaEvents.createBus();

		assertThrows(NullPointerException.class, () -> bus.subscribe((Class<PingEvent>) null, e -> { }));
		assertThrows(NullPointerException.class, () -> bus.subscribe(PingEvent.class, null));
		assertThrows(NullPointerException.class, () -> bus.post(null));
	}

	@Test
	void eventNameDefaultsToSimpleClassName() {
		assertEquals("PingEvent", new PingEvent().getName());
	}

	@Test
	void loaderReadyEventSnapshotIsImmutable() {
		List<MagmaModInfo> source = new ArrayList<>();
		source.add(new MagmaModInfo("a", "A", "1.0", ""));
		LoaderReadyEvent event = new LoaderReadyEvent(source);
		source.clear();

		assertEquals(1, event.getMods().size());
		assertThrows(UnsupportedOperationException.class, () -> event.getMods().clear());
	}

	@Test
	void dispatchResultFailuresAreImmutable() {
		MagmaDispatchResult result = new MagmaDispatchResult(0, new ArrayList<>());

		assertThrows(UnsupportedOperationException.class, () -> result.getFailures().add(new Exception()));
	}
}
