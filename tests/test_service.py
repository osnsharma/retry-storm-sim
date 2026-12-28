import random
import unittest

from retrysim.service import Service


class ServiceTest(unittest.TestCase):
    def test_the_degraded_window_is_half_open(self):
        service = Service(degraded_from=10.0, degraded_to=20.0)
        self.assertFalse(service.degraded(9.99))
        self.assertTrue(service.degraded(10.0))
        self.assertTrue(service.degraded(19.99))
        self.assertFalse(service.degraded(20.0))

    def test_a_degraded_attempt_is_slower(self):
        service = Service(base_latency=0.1, degraded_from=0.0, degraded_to=1.0, degraded_multiplier=3.0)
        latency, _ok = service.attempt(0.5, random.Random(0))
        self.assertAlmostEqual(latency, 0.3)

    def test_a_healthy_attempt_uses_the_base_latency(self):
        service = Service(base_latency=0.1, degraded_from=10.0, degraded_to=20.0)
        latency, _ok = service.attempt(1.0, random.Random(0))
        self.assertAlmostEqual(latency, 0.1)

    def test_the_failure_rate_is_roughly_what_was_asked_for(self):
        service = Service(degraded_from=0.0, degraded_to=100.0, degraded_fail_rate=0.6)
        rng = random.Random(7)
        failures = sum(1 for _ in range(1000) if not service.attempt(1.0, rng)[1])
        self.assertGreater(failures / 1000, 0.5)
        self.assertLess(failures / 1000, 0.7)

    def test_a_healthy_service_fails_rarely(self):
        service = Service(fail_rate=0.02)
        rng = random.Random(7)
        failures = sum(1 for _ in range(1000) if not service.attempt(1.0, rng)[1])
        self.assertLess(failures / 1000, 0.05)

    def test_zero_slots_is_refused(self):
        with self.assertRaises(ValueError):
            Service(slots=0)

    def test_a_zero_latency_is_refused(self):
        with self.assertRaises(ValueError):
            Service(base_latency=0)


if __name__ == "__main__":
    unittest.main()
