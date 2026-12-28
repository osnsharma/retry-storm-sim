"""The same traffic under five retry policies, one of which is no retries at all."""

from retrysim import Policy, Service, simulate
from retrysim.sim import arrivals

times = arrivals(600, 20.0, seed=1)
service = Service(
    slots=8,
    base_latency=0.12,
    degraded_from=10.0,
    degraded_to=24.0,
    degraded_multiplier=4.0,
    degraded_fail_rate=0.6,
)
print("600 requests over %.0f seconds, 20 per second" % times[-1])
print("8 slots at 120 ms, so about 66 per second when healthy and 16 per second while degraded")
print("degraded from 10s to 24s: four times slower, 60% of attempts fail")
print()

policies = (
    Policy("no retries", 1),
    Policy("fixed x3, 200ms", 3, 0.2),
    Policy("exp x3, no jitter", 3, 0.1, True, "none"),
    Policy("exp x3, full jitter", 3, 0.1, True, "full"),
    Policy("exp x3, jitter+budget", 3, 0.1, True, "full", 0.1),
)

print("%-22s %10s %9s %7s %8s %8s" % ("policy", "succeeded", "attempts", "amp", "p50", "p99"))
results = {}
for policy in policies:
    result = simulate(times, policy, service, seed=2)
    results[policy.name] = result
    print(
        "%-22s %6d/600 %9d %7.2f %7.2fs %7.2fs"
        % (policy.name, result.succeeded, result.attempts, result.amplification, result.percentile(0.50), result.percentile(0.99))
    )

print("\nwhat the table says:")
none = results["no retries"]
retry = results["exp x3, full jitter"]
budget = results["exp x3, jitter+budget"]
print(
    "  retries raise completion from %d to %d of 600, and take the median"
    % (none.succeeded, retry.succeeded)
)
print(
    "  request from %.2fs to %.2fs and the p99 from %.2fs to %.2fs: the"
    % (none.percentile(0.50), retry.percentile(0.50), none.percentile(0.99), retry.percentile(0.99))
)
print("  retries are paid for by everyone in the queue, not just by the failures.")
print(
    "  a retry budget gives up %d completions and brings the median back to %.2fs"
    % (retry.succeeded - budget.succeeded, budget.percentile(0.50))
)
print("  and the p99 to %.2fs." % budget.percentile(0.99))
