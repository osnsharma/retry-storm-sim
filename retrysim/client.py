"""Retry policies, and the two things that decide whether they help or hurt.

Backoff spreads attempts out. Jitter desynchronises clients that failed at the
same moment, which is the difference between a queue that drains and one that
stays full. A retry budget caps retries as a fraction of successful calls, so a
service that is failing hard does not get retried hard as well.
"""

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    name: str = "no retries"
    max_attempts: int = 1
    base_delay: float = 0.1
    exponential: bool = False
    jitter: str = "none"          # none | full | equal
    retry_budget: float = None    # retries allowed per success

    def __post_init__(self):
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if self.jitter not in ("none", "full", "equal"):
            raise ValueError("jitter must be none, full or equal")

    def delay(self, attempt, rng):
        """Seconds to wait after attempt number `attempt` (1 based) failed."""
        if attempt >= self.max_attempts:
            return None
        raw = self.base_delay * (2 ** (attempt - 1) if self.exponential else 1)
        if self.jitter == "full":
            return rng.uniform(0, raw)
        if self.jitter == "equal":
            return raw / 2 + rng.uniform(0, raw / 2)
        return raw
