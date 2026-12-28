"""One event loop: arrivals, attempts, completions and retries.

Requests wait for a slot, an attempt takes a slot for its latency, and a failed
attempt may come back later. Everything is measured per request, so a policy
that raises attempts without raising successes is visible as amplification
without goodput.
"""

import heapq
import random
from dataclasses import dataclass, field as dc_field

from .client import Policy
from .service import Service


@dataclass
class _Request:
    id: int
    arrived: float
    attempts: int = 0
    first_attempt: float = 0.0
    finished: float = 0.0
    ok: bool = False


@dataclass
class Result:
    requests: int
    succeeded: int
    attempts: int
    retries: int
    dropped: int
    latencies: list = dc_field(default_factory=list)
    peak_load: float = 0.0
    duration: float = 0.0

    @property
    def goodput(self):
        return self.succeeded / self.duration if self.duration else 0.0

    @property
    def amplification(self):
        return self.attempts / self.requests if self.requests else 0.0

    def percentile(self, fraction):
        if not self.latencies:
            return 0.0
        values = sorted(self.latencies)
        return values[min(len(values) - 1, int(round(fraction * (len(values) - 1))))]

    def describe(self):
        return (
            "succeeded %3d/%3d, attempts %4d (x%.2f), retries %3d, dropped %2d, "
            "p50 %.2fs, p99 %.2fs, goodput %.1f/s"
            % (
                self.succeeded,
                self.requests,
                self.attempts,
                self.amplification,
                self.retries,
                self.dropped,
                self.percentile(0.50),
                self.percentile(0.99),
                self.goodput,
            )
        )


def arrivals(count, rate, seed=0):
    """A steady stream of requests, in seconds."""
    rng = random.Random(seed)
    times = []
    now = 0.0
    for _ in range(count):
        now += rng.expovariate(rate)
        times.append(now)
    return times


def simulate(times, policy, service=None, seed=0, retry_cap=None):
    """Run the trace through the service under one policy."""
    service = service or Service()
    rng = random.Random(seed)
    queue = []
    running = 0
    successes = 0
    retries_used = 0
    result = Result(len(times), 0, 0, 0, 0)
    heap = []
    requests = {}
    load = []
    for index, when in enumerate(times):
        heapq.heappush(heap, (when, "arrive", index))
        requests[index] = _Request(index, when)

    def start(request, now):
        nonlocal running
        latency, ok = service.attempt(now, rng)
        request.attempts += 1
        result.attempts += 1
        running += 1
        heapq.heappush(heap, (now + latency, "finish", (request.id, ok)))

    while heap:
        now, kind, payload = heapq.heappop(heap)
        if kind == "arrive":
            if running < service.slots:
                start(requests[payload], now)
            else:
                queue.append(payload)
        elif kind == "retry":
            if running < service.slots:
                start(requests[payload], now)
            else:
                queue.append(payload)
        else:
            request_id, ok = payload
            running -= 1
            request = requests[request_id]
            if ok:
                if not request.ok:
                    request.ok = True
                    result.succeeded += 1
                    successes += 1
                    result.latencies.append(now - request.arrived)
            else:
                budget_left = True
                if policy.retry_budget is not None:
                    budget_left = retries_used < int(policy.retry_budget * successes)
                delay = policy.delay(request.attempts, rng)
                if delay is not None and budget_left:
                    retries_used += 1
                    result.retries += 1
                    heapq.heappush(heap, (now + delay, "retry", request_id))
                else:
                    result.dropped += 1
                    request.finished = now
            if queue and running < service.slots:
                start(requests[queue.pop(0)], now)
        load.append((now, running))

    # Goodput is measured over the offered window, not over the time the last
    # request happened to finish: otherwise a policy that gives up early looks
    # better per second than one that keeps working.
    result.duration = max(times, default=0.0) or 1.0
    result.peak_load = max((value for _time, value in load), default=0)
    return result
