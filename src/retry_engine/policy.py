import asyncio
import math
import random
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import wraps
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
T = TypeVar("T")


@dataclass(frozen=True)
class RetryPolicy:
    attempts: int = 3
    delay: float = 0.1
    factor: float = 2.0
    max_delay: float = 30.0
    jitter: float = 0.2
    timeout: float | None = None
    exceptions: tuple[type[Exception], ...] = (Exception,)

    def __post_init__(self) -> None:
        if (
            isinstance(self.attempts, bool)
            or not isinstance(self.attempts, int)
            or self.attempts < 1
        ):
            raise ValueError("attempts must be a positive integer")
        for name in ("delay", "factor", "max_delay", "jitter", "timeout"):
            value = getattr(self, name)
            if name == "timeout" and value is None:
                continue
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"{name} must be a finite number")
            if value < 0 or (name in ("factor", "timeout") and value == 0):
                raise ValueError(f"{name} is out of range")
        if self.jitter > 1:
            raise ValueError("jitter must be between zero and one")
        if not isinstance(self.exceptions, tuple) or not self.exceptions:
            raise ValueError("exceptions must be a nonempty tuple")
        if any(
            not isinstance(item, type) or not issubclass(item, Exception)
            for item in self.exceptions
        ):
            raise TypeError("exceptions must contain Exception subclasses")

    def wait(self, attempt: int, *, random_value: float | None = None) -> float:
        if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 1:
            raise ValueError("attempt must be positive")
        if random_value is not None and (
            isinstance(random_value, bool)
            or not isinstance(random_value, (int, float))
            or not math.isfinite(random_value)
            or not 0 <= random_value <= 1
        ):
            raise ValueError("random_value must be between zero and one")
        if self.delay == 0:
            return 0.0
        try:
            base = min(self.max_delay, self.delay * self.factor ** (attempt - 1))
        except OverflowError:
            base = self.max_delay
        sample = random.random() if random_value is None else random_value
        return min(self.max_delay, base * (1 - self.jitter + 2 * self.jitter * sample))

    def _remaining(self, started: float, clock: Callable[[], float]) -> float | None:
        if self.timeout is None:
            return None
        remaining = self.timeout - (clock() - started)
        if remaining <= 0:
            raise TimeoutError("Retry deadline exceeded")
        return remaining

    def call(
        self,
        operation: Callable[[], T],
        *,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> T:
        started = clock()
        for attempt in range(1, self.attempts + 1):
            self._remaining(started, clock)
            try:
                result = operation()
            except self.exceptions:
                if attempt == self.attempts:
                    raise
                remaining = self._remaining(started, clock)
                delay = self.wait(attempt)
                sleep(delay if remaining is None else min(delay, remaining))
            else:
                self._remaining(started, clock)
                return result
        raise RuntimeError("Unreachable retry state")

    async def acall(self, operation: Callable[[], Awaitable[T]]) -> T:
        started = time.monotonic()
        for attempt in range(1, self.attempts + 1):
            remaining = self._remaining(started, time.monotonic)
            try:
                if remaining is None:
                    return await operation()
                return await asyncio.wait_for(operation(), timeout=remaining)
            except self.exceptions:
                if attempt == self.attempts:
                    raise
                remaining = self._remaining(started, time.monotonic)
                delay = self.wait(attempt)
                await asyncio.sleep(delay if remaining is None else min(delay, remaining))
        raise RuntimeError("Unreachable retry state")


def retry(**options):
    policy = RetryPolicy(**options)

    def decorate(function: Callable[P, T]) -> Callable[P, T]:
        @wraps(function)
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> T:
            return policy.call(lambda: function(*args, **kwargs))

        return wrapped

    return decorate


def retry_async(**options):
    policy = RetryPolicy(**options)

    def decorate(function: Callable[P, Awaitable[T]]) -> Callable[P, Awaitable[T]]:
        @wraps(function)
        async def wrapped(*args: P.args, **kwargs: P.kwargs) -> T:
            return await policy.acall(lambda: function(*args, **kwargs))

        return wrapped

    return decorate
