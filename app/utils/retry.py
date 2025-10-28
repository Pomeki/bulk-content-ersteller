from __future__ import annotations

from typing import Callable, TypeVar

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


R = TypeVar("R")


def with_retry(fn: Callable[[], R]) -> R:
    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
    )
    def _wrapped() -> R:
        return fn()

    return _wrapped()


