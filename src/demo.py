"""Offline fixtures for a fixed, testable token bucket assignment."""

from .schemas import SpecArtifact

SPEC = SpecArtifact(
    feature_name="Token Bucket Rate Limiter",
    requirements=[
        "Allow an initial burst up to capacity.",
        "Refill from elapsed monotonic time and clamp to capacity.",
        "Protect refill and consumption with a shared lock.",
        "Accept a controllable monotonic clock with fractional seconds.",
        "Reject non-finite, zero, or negative capacity, rate, and requests.",
    ],
    test_cases=["Burst exhaustion", "Fractional refill", "Capacity clamp", "Invalid input", "Concurrent consumption"],
    interfaces="TokenBucket(capacity, rate, clock=monotonic).allow(amount=1) -> bool",
)

SOLUTION = """from math import isfinite
from threading import Lock
from time import monotonic


class TokenBucket:
    def __init__(self, capacity, rate, clock=monotonic):
        if not isfinite(capacity) or not isfinite(rate) or capacity <= 0 or rate <= 0:
            raise ValueError("capacity and rate must be positive and finite")
        self.capacity = capacity
        self.rate = rate
        self.clock = clock
        self.tokens = capacity
        self.updated_at = clock()
        self.lock = Lock()

    def allow(self, amount=1):
        if not isfinite(amount) or amount <= 0:
            raise ValueError("amount must be positive and finite")
        with self.lock:
            now = self.clock()
            elapsed = now - self.updated_at
            if elapsed > 0:
                self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
                self.updated_at = now
            if self.tokens < amount:
                return False
            self.tokens -= amount
            return True
"""

CODER_TESTS = """import pytest
from solution import TokenBucket


def test_burst_exhaustion():
    bucket = TokenBucket(2, 1, clock=lambda: 0)
    assert bucket.allow()
    assert bucket.allow()
    assert not bucket.allow()


def test_invalid_request():
    bucket = TokenBucket(2, 1)
    with pytest.raises(ValueError):
        bucket.allow(-1)
"""

ACCEPTANCE = """from concurrent.futures import ThreadPoolExecutor
from solution import TokenBucket


def test_fractional_refill():
    now = [0.0]
    bucket = TokenBucket(1, 1_000_000, clock=lambda: now[0])
    assert bucket.allow()
    now[0] = 0.0000005
    assert not bucket.allow()
    now[0] = 0.000001
    assert bucket.allow()


def test_capacity_clamp():
    now = [0.0]
    bucket = TokenBucket(2, 3, clock=lambda: now[0])
    assert bucket.allow(2)
    now[0] = 100.0
    assert bucket.allow(2)
    assert not bucket.allow()


def test_concurrent_consumption():
    bucket = TokenBucket(12, 1, clock=lambda: 0)
    with ThreadPoolExecutor(max_workers=8) as workers:
        assert sum(workers.map(lambda _: bucket.allow(), range(64))) == 12
"""
