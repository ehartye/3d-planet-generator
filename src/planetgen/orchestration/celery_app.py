"""Celery application factory and configuration for the planet generation pipeline.

Provides ``create_celery_app`` which returns either a real Celery application
(when the ``celery`` package is installed) or a lightweight stub that allows
task registration and synchronous execution without a broker.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CeleryConfig:
    """Configuration for the Celery application."""

    broker_url: str = "redis://localhost:6379/0"
    result_backend: str = "redis://localhost:6379/1"
    task_serializer: str = "json"
    result_serializer: str = "json"
    accept_content: list[str] = field(default_factory=lambda: ["json"])
    task_track_started: bool = True
    worker_prefetch_multiplier: int = 1  # fair scheduling


def create_celery_app(config: CeleryConfig | None = None) -> object:
    """Create and configure a Celery application.

    Returns a Celery app instance, or a stub if Celery is not installed.
    """
    config = config or CeleryConfig()

    try:
        from celery import Celery
    except ImportError:
        # Return a stub that can be used for task registration without Celery
        return _CeleryStub(config)

    app = Celery("planetgen")
    app.conf.update(
        broker_url=config.broker_url,
        result_backend=config.result_backend,
        task_serializer=config.task_serializer,
        result_serializer=config.result_serializer,
        accept_content=config.accept_content,
        task_track_started=config.task_track_started,
        worker_prefetch_multiplier=config.worker_prefetch_multiplier,
    )
    return app


class _CeleryStub:
    """Stub Celery app for when Celery is not installed.

    Allows task registration and direct synchronous execution
    without an actual Celery broker.
    """

    def __init__(self, config: CeleryConfig) -> None:
        self.config = config
        self._tasks: dict[str, callable] = {}

    def task(self, *args, **kwargs):
        """Decorator that registers a task function."""

        def decorator(func):
            self._tasks[func.__name__] = func
            func.delay = lambda *a, **kw: func(*a, **kw)
            func.apply_async = lambda args=(), kwargs=None, **opts: func(
                *args, **(kwargs or {})
            )
            func.name = func.__name__
            return func

        if args and callable(args[0]):
            return decorator(args[0])
        return decorator

    @property
    def conf(self):
        return self

    def update(self, **kwargs):
        pass
