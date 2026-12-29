import asyncio

import pytest

from retry_engine import RetryPolicy, retry, retry_async


def test_sync_retries_and_preserves_return():
    attempts = []
    sleeps = []

    def operation():
        attempts.append(1)
        if len(attempts) < 3:
            raise ValueError("temporary")
        return 42

    assert RetryPolicy(attempts=3, delay=1, jitter=0).call(operation, sleep=sleeps.append) == 42
    assert sleeps == [1, 2]


def test_exhaustion_and_filter():
    def fail():
        raise ValueError("bad")

    with pytest.raises(ValueError):
        RetryPolicy(attempts=2, delay=0).call(fail)
    with pytest.raises(ValueError):
        RetryPolicy(exceptions=(OSError,)).call(fail)


def test_decorator():
    @retry(attempts=1)
    def add(a, b=1):
        return a + b

    assert add(2, b=4) == 6
    assert add.__name__ == "add"


@pytest.mark.parametrize(
    "options",
    [
        {"attempts": 0},
        {"attempts": True},
        {"delay": -1},
        {"delay": float("nan")},
        {"factor": 0},
        {"jitter": 2},
        {"timeout": 0},
        {"max_delay": -1},
        {"exceptions": ()},
        {"exceptions": (KeyboardInterrupt,)},
    ],
)
def test_validation(options):
    with pytest.raises((ValueError, TypeError)):
        RetryPolicy(**options)


def test_delay_cap_and_jitter():
    policy = RetryPolicy(delay=2, max_delay=3, jitter=0.5)
    assert policy.wait(1, random_value=0) == 1
    assert policy.wait(100000, random_value=1) == 3


def test_sync_timeout_before_retry():
    times = iter([0, 0, 2])
    with pytest.raises(TimeoutError):
        RetryPolicy(delay=0, timeout=1).call(
            lambda: (_ for _ in ()).throw(ValueError()), clock=lambda: next(times)
        )


def test_sync_late_return():
    times = iter([0, 0, 2])
    with pytest.raises(TimeoutError):
        RetryPolicy(timeout=1).call(lambda: 42, clock=lambda: next(times))


def test_async_retry_decorator():
    async def scenario():
        attempts = []

        @retry_async(attempts=2, delay=0)
        async def operation(value):
            attempts.append(1)
            if len(attempts) == 1:
                raise OSError()
            return value

        assert await operation(9) == 9

    asyncio.run(scenario())


def test_async_timeout_and_cancellation():
    async def scenario():
        with pytest.raises(TimeoutError):
            await RetryPolicy(timeout=0.01).acall(lambda: asyncio.sleep(1))

        async def cancel():
            raise asyncio.CancelledError()

        with pytest.raises(asyncio.CancelledError):
            await RetryPolicy().acall(cancel)

    asyncio.run(scenario())


def test_async_exhaustion_and_non_retryable():
    async def fail():
        raise ValueError()

    async def scenario():
        with pytest.raises(ValueError):
            await RetryPolicy(attempts=2, delay=0).acall(fail)
        with pytest.raises(ValueError):
            await RetryPolicy(exceptions=(OSError,)).acall(fail)

    asyncio.run(scenario())


@pytest.mark.parametrize("attempt", [0, -1, True, 1.2, "2"])
def test_wait_invalid_attempt(attempt):
    with pytest.raises(ValueError):
        RetryPolicy().wait(attempt)


@pytest.mark.parametrize("sample", [-1, 2, float("nan"), True, "x"])
def test_wait_invalid_random(sample):
    with pytest.raises(ValueError):
        RetryPolicy().wait(1, random_value=sample)


def test_zero_delay_large_attempt():
    assert RetryPolicy(delay=0).wait(100000) == 0
