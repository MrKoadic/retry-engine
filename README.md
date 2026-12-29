retry-engine
============

A small Python library for bounded retries, exponential backoff and deadlines. Use it around transient operations with known failure modes.

Requirements
------------

Python 3.11 or newer. The library has no runtime dependencies.

Install from source
-------------------

```sh
git clone https://github.com/MrKoadic/retry-engine.git
cd retry-engine
python -m venv .venv
. .venv/bin/activate
python -m pip install .
```

On Windows, activate with `.venv\Scripts\activate`.

Synchronous usage
-----------------

```python
from urllib.error import URLError
from urllib.request import urlopen

from retry_engine import retry


@retry(
    attempts=4, delay=0.25, factor=2, max_delay=5, jitter=0.2, timeout=15, exceptions=(URLError,)
)
def fetch_status():
    with urlopen("http://localhost:8000/health", timeout=2) as response:
        return response.status


print(fetch_status())
```

`attempts` includes the initial call. The delay before retry number `k` starts at `delay * factor ** (k - 1)`, capped by `max_delay`. Symmetric uniform jitter changes that delay by up to the configured fraction, and the result is capped again. With `jitter=0`, delays are deterministic.

Asynchronous usage
------------------

```python
import asyncio

from retry_engine import retry_async


@retry_async(attempts=3, delay=0.1, exceptions=(ConnectionError,))
async def fetch_value():
    await asyncio.sleep(0.01)
    return 42


async def main():
    value = await fetch_value()
    print(value)


asyncio.run(main())
```

Use a single retry layer for a given operation. Nesting policies or decorators multiplies the maximum attempts when failures occur.

Policy API
----------

`RetryPolicy` is a frozen dataclass. Its defaults are three attempts, 0.1 seconds initial delay, multiplier 2, 30 seconds maximum delay, 20% jitter and no deadline. The default exception filter is `(Exception,)`; narrow it for production operations. `KeyboardInterrupt`, `SystemExit` and asynchronous cancellation are never retried.

`policy.call(operation)` accepts a zero-argument synchronous callable. `policy.acall(operation)` accepts a zero-argument callable returning an awaitable. Decorators preserve function names and accept the original function arguments. The last matching exception is raised when attempts are exhausted. Exceptions outside the configured filter propagate immediately.

Deadlines and side effects
--------------------------

`timeout` is a total deadline across attempts and delays. Synchronous code checks this deadline before each attempt and after success. It cannot interrupt a running function, so configure an underlying socket, database or HTTP timeout too. A successful result arriving after the deadline raises `TimeoutError`; the underlying side effect may already have happened. A final failing attempt propagates its original exception.

Async operations use `asyncio.wait_for` with the remaining budget. Cancellation is cooperative: a coroutine that blocks the event loop or suppresses cancellation can overrun the deadline. Sleep is limited to the remaining budget, and no new attempt begins after expiry. Only retry idempotent operations, or use an application idempotency key.

Testing and development
-----------------------

```sh
python -m pip install -e '.[dev]'
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m build
```

The test command enforces at least 80% statement coverage. Tests use injected clocks and sleeps for synchronous timing, and bounded async waits. Package distribution names are installation metadata; this project does not claim ownership of a public package registry name.

Contributing
------------

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [SECURITY.md](SECURITY.md).

License
-------

[MIT](LICENSE).
