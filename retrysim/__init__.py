"""Simulate retries against a degraded service, and see the storm they cause."""

from .client import Policy
from .service import Service
from .sim import Result, simulate

__all__ = ["Policy", "Result", "Service", "simulate"]
