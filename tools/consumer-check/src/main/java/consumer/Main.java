package consumer;

import io.github.magma.api.Magma;
import io.github.magma.api.MagmaDispatchResult;
import io.github.magma.api.MagmaEnvironment;
import io.github.magma.api.MagmaEventBus;
import io.github.magma.api.MagmaModInfo;
import io.github.magma.api.MagmaSubscription;
import io.github.magma.api.event.LoaderReadyEvent;
import io.github.magma.api.MagmaEvents;

import java.util.Collections;

/**
 * Minimal consumer of the published magma-api artifact. Uses only public API.
 * Outside Magma Core, Magma.isAvailable() is false and the facade must not throw.
 */
public final class Main {
	private Main() {
	}

	public static void main(String[] args) {
		boolean available = Magma.isAvailable();
		System.out.println("magma available: " + available);

		// A private bus works without any loader, so the consumer can check event dispatch itself.
		MagmaEventBus bus = MagmaEvents.createBus();
		final int[] calls = {0};
		MagmaSubscription sub = bus.subscribe(LoaderReadyEvent.class, event -> calls[0]++);
		MagmaDispatchResult result = bus.post(new LoaderReadyEvent(Collections.singletonList(
				new MagmaModInfo("consumer", "Consumer", "0.0.0", ""))));
		if (!result.isSuccessful() || result.getDelivered() != 1 || calls[0] != 1) {
			throw new IllegalStateException("Event bus check failed: delivered=" + result.getDelivered()
					+ " calls=" + calls[0]);
		}
		sub.cancel();

		if (!available) {
			// Calling these outside Magma Core must fail in a documented way.
			try {
				MagmaEnvironment env = Magma.getEnvironment();
				throw new IllegalStateException("getEnvironment() returned without a loader: " + env);
			} catch (IllegalStateException expected) {
				// expected
			}
		}

		System.out.println("CONSUMER_OK");
	}
}
