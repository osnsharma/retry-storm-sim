"""Command line: run one retry policy against a degraded service."""

import argparse
import sys

from .client import Policy
from .service import Service
from .sim import arrivals, simulate

POLICIES = {
    "none": lambda args: Policy("no retries", 1),
    "fixed": lambda args: Policy("fixed", args.attempts, args.delay),
    "exp": lambda args: Policy("exponential", args.attempts, args.delay, True, "none"),
    "jitter": lambda args: Policy("exponential with full jitter", args.attempts, args.delay, True, "full"),
    "budget": lambda args: Policy("exponential with jitter and a budget", args.attempts, args.delay, True, "full", args.retry_budget),
}


def cmd_run(args):
    times = arrivals(args.requests, args.rate, seed=args.seed)
    service = Service(
        slots=args.slots,
        base_latency=args.latency,
        degraded_from=args.degraded_from,
        degraded_to=args.degraded_to,
        degraded_multiplier=args.degraded_multiplier,
        degraded_fail_rate=args.degraded_fail_rate,
    )
    policy = POLICIES[args.policy](args)
    result = simulate(times, policy, service, seed=args.seed)
    print("%d requests at %.0f/s, %d slots, degraded %.0fs to %.0fs" % (args.requests, args.rate, args.slots, args.degraded_from, args.degraded_to))
    print("%s: %s" % (policy.name, result.describe()))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="retry-storm-sim",
        description="Simulate retries against a service that is having a bad few seconds.",
    )
    subs = parser.add_subparsers(dest="command", required=True)
    run = subs.add_parser("run", help="run one policy")
    run.add_argument("--policy", choices=sorted(POLICIES), default="jitter")
    run.add_argument("--requests", type=int, default=600)
    run.add_argument("--rate", type=float, default=20.0)
    run.add_argument("--attempts", type=int, default=3)
    run.add_argument("--delay", type=float, default=0.1)
    run.add_argument("--retry-budget", type=float, default=0.1)
    run.add_argument("--slots", type=int, default=8)
    run.add_argument("--latency", type=float, default=0.12)
    run.add_argument("--degraded-from", type=float, default=10.0)
    run.add_argument("--degraded-to", type=float, default=24.0)
    run.add_argument("--degraded-multiplier", type=float, default=4.0)
    run.add_argument("--degraded-fail-rate", type=float, default=0.6)
    run.add_argument("--seed", type=int, default=1)
    run.set_defaults(func=cmd_run)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
