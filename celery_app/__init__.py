import asyncio
import sys
import time
from typing import Any

from celery import Celery, Task
from celery.result import AsyncResult

from app.config import Settings
from celery_app.tasks import fetch_and_store_prices


class MinuteTask(Task):
    """Attach the producer's minute before delivery so redelivery keeps its identity."""

    def apply_async(self, args: tuple[Any, ...] | None = None,
                    kwargs: dict[str, Any] | None = None, **options: Any) -> AsyncResult:
        """Stamp new messages while preserving an explicitly supplied timestamp."""
        payload = dict(kwargs or {})
        if not args:
            payload.setdefault("timestamp", int(time.time()) // 60 * 60)
        return super().apply_async(args=args, kwargs=payload, **options)


def create_celery(settings: Settings | None = None) -> Celery:
    """Build an isolated Celery instance and register the minute poll."""
    config = settings or Settings()
    instance = Celery("prices", broker=str(config.redis_url), backend=str(config.redis_url),
                      set_as_current=False)
    name = "fetch_and_store_prices"
    instance.conf.update(timezone="UTC", worker_prefetch_multiplier=1,
        result_expires=3600, beat_schedule={
            "index-prices": {"task": name, "schedule": 60.0, "options": {"expires": 55}}
        })

    @instance.task(name=name, shared=False, base=MinuteTask)
    def poll(timestamp: int) -> None:
        """Run one bounded collection cycle with a fresh event loop."""
        if int(time.time()) // 60 == timestamp // 60:
            asyncio.run(fetch_and_store_prices(config, timestamp))

    return instance


def main() -> None:
    """Start a Celery role using the factory and command-line arguments."""
    create_celery().start(argv=sys.argv[1:])
