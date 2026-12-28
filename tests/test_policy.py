import random
import unittest

from retrysim.client import Policy


class DelayTest(unittest.TestCase):
    def test_no_retry_after_the_last_attempt(self):
        self.assertIsNone(Policy(max_attempts=1).delay(1, random.Random(0)))
        self.assertIsNone(Policy(max_attempts=3).delay(3, random.Random(0)))

    def test_a_fixed_delay_does_not_grow(self):
        policy = Policy(max_attempts=3, base_delay=0.2)
        self.assertAlmostEqual(policy.delay(1, random.Random(0)), 0.2)
        self.assertAlmostEqual(policy.delay(2, random.Random(0)), 0.2)

    def test_exponential_backoff_doubles(self):
        policy = Policy(max_attempts=4, base_delay=0.1, exponential=True)
        self.assertAlmostEqual(policy.delay(1, random.Random(0)), 0.1)
        self.assertAlmostEqual(policy.delay(2, random.Random(0)), 0.2)
        self.assertAlmostEqual(policy.delay(3, random.Random(0)), 0.4)

    def test_full_jitter_stays_inside_the_window(self):
        policy = Policy(max_attempts=3, base_delay=0.4, exponential=True, jitter="full")
        rng = random.Random(3)
        for _ in range(50):
            self.assertLessEqual(policy.delay(2, rng), 0.8)

    def test_equal_jitter_is_at_least_half_the_delay(self):
        policy = Policy(max_attempts=3, base_delay=0.4, jitter="equal")
        rng = random.Random(3)
        for _ in range(50):
            self.assertGreaterEqual(policy.delay(1, rng), 0.2)

    def test_jitter_spreads_clients_that_failed_together(self):
        policy = Policy(max_attempts=3, base_delay=0.4, jitter="full")
        rng = random.Random(5)
        values = {round(policy.delay(1, rng), 3) for _ in range(20)}
        self.assertGreater(len(values), 10)

    def test_a_bad_jitter_mode_is_refused(self):
        with self.assertRaises(ValueError):
            Policy(jitter="sometimes")

    def test_zero_attempts_is_refused(self):
        with self.assertRaises(ValueError):
            Policy(max_attempts=0)


if __name__ == "__main__":
    unittest.main()
