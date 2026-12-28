import unittest

from retrysim import Policy, Service, simulate
from retrysim.sim import arrivals


def trace(count=120, rate=20.0):
    return arrivals(count, rate, seed=1)


class AccountingTest(unittest.TestCase):
    def test_every_request_is_accounted_for(self):
        result = simulate(trace(), Policy("none", 1), seed=2)
        self.assertEqual(result.succeeded + result.dropped, result.requests)

    def test_attempts_are_at_least_requests(self):
        self.assertGreaterEqual(simulate(trace(), Policy("x3", 3, 0.2), seed=2).attempts, 120)

    def test_attempts_never_exceed_the_attempt_cap(self):
        result = simulate(trace(), Policy("x3", 3, 0.2), seed=2)
        self.assertLessEqual(result.attempts, 3 * result.requests)

    def test_no_retries_means_one_attempt_per_request(self):
        result = simulate(trace(), Policy("none", 1), seed=2)
        self.assertEqual(result.attempts, result.requests)
        self.assertEqual(result.retries, 0)

    def test_a_retry_budget_caps_the_retries(self):
        service = Service(degraded_from=0.0, degraded_to=10.0, degraded_fail_rate=0.6)
        unrestricted = simulate(trace(), Policy("x3", 3, 0.2), service, seed=2)
        budgeted = simulate(trace(), Policy("x3", 3, 0.2, retry_budget=0.05), service, seed=2)
        self.assertGreater(unrestricted.retries, 0)
        self.assertLess(budgeted.retries, unrestricted.retries)

    def test_the_peak_load_respects_the_slots(self):
        result = simulate(trace(), Policy("x3", 3, 0.2), Service(slots=4), seed=2)
        self.assertLessEqual(result.peak_load, 4)

    def test_duration_is_the_offered_window(self):
        times = trace()
        self.assertAlmostEqual(simulate(times, Policy("none", 1)).duration, times[-1])

    def test_the_same_seed_gives_the_same_result(self):
        first = simulate(trace(), Policy("x3", 3, 0.2), seed=5)
        second = simulate(trace(), Policy("x3", 3, 0.2), seed=5)
        self.assertEqual(first.describe(), second.describe())

    def test_percentiles_are_ordered(self):
        result = simulate(trace(), Policy("x3", 3, 0.2), seed=2)
        self.assertLessEqual(result.percentile(0.5), result.percentile(0.99))

    def test_describe_names_the_amplification(self):
        self.assertIn("attempts", simulate(trace(), Policy("none", 1)).describe())

    def test_an_empty_trace_is_harmless(self):
        result = simulate([], Policy("none", 1))
        self.assertEqual((result.requests, result.succeeded), (0, 0))


class BehaviourTest(unittest.TestCase):
    def test_retries_complete_more_requests_than_none(self):
        times = trace(300, 20.0)
        service = Service(degraded_from=5.0, degraded_to=15.0, degraded_fail_rate=0.6)
        without = simulate(times, Policy("none", 1), service, seed=2)
        with_retries = simulate(times, Policy("x3", 3, 0.2), service, seed=2)
        self.assertGreater(with_retries.succeeded, without.succeeded)

    def test_retries_raise_the_median_latency(self):
        times = trace(300, 20.0)
        service = Service(degraded_from=5.0, degraded_to=15.0, degraded_fail_rate=0.6)
        without = simulate(times, Policy("none", 1), service, seed=2)
        with_retries = simulate(times, Policy("x3", 3, 0.2), service, seed=2)
        self.assertGreater(with_retries.percentile(0.5), without.percentile(0.5))

    def test_arrivals_are_ordered_and_deterministic(self):
        first = arrivals(50, 10.0, seed=3)
        self.assertEqual(first, sorted(first))
        self.assertEqual(first, arrivals(50, 10.0, seed=3))


if __name__ == "__main__":
    unittest.main()
