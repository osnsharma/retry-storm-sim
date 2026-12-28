"""A service with a fixed number of slots and a window where it goes bad.

The degradation is the whole point: while it lasts, latency triples and a share
of attempts fail. A retry policy that looks harmless at 1% failures becomes a
load multiplier at 40%, which is how a service that is merely slow turns into a
service that is down.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Service:
    slots: int = 8
    base_latency: float = 0.12
    degraded_from: float = 10.0
    degraded_to: float = 18.0
    degraded_multiplier: float = 3.0
    fail_rate: float = 0.02
    degraded_fail_rate: float = 0.40

    def __post_init__(self):
        if self.slots < 1:
            raise ValueError("slots must be at least 1")
        if self.base_latency <= 0:
            raise ValueError("latency must be positive")

    def degraded(self, now):
        return self.degraded_from <= now < self.degraded_to

    def attempt(self, now, rng):
        """Returns (latency, ok) for one attempt starting at now."""
        if self.degraded(now):
            latency = self.base_latency * self.degraded_multiplier
            ok = rng.random() >= self.degraded_fail_rate
        else:
            latency = self.base_latency
            ok = rng.random() >= self.fail_rate
        return latency, ok
