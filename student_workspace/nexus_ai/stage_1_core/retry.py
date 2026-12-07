"""NexusAI Stage 1 — Retry Decorator & Timed Ingestion Context Manager."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import time


def retry_with_backoff(
    max_attempts: int = 3,
    base_delay: float = 0.2,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
    sleep_fn: Callable[[float], None] = time.sleep,
):
    """Decorator factory with functools.wraps and exponential backoff."""
    # TODO: реализуй валидацию аргументов и декоратор с экспоненциальной задержкой
    raise NotImplementedError


@contextmanager
def timed_ingestion(
    stage: str,
    metrics: dict[str, float],
    clock_fn: Callable[[], float] = time.perf_counter,
) -> Iterator[str]:
    """Context manager recording elapsed duration into metrics[stage]."""
    # TODO: измеряй время в try/finally даже при возникновении исключений
    raise NotImplementedError
