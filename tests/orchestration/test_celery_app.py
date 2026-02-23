"""Tests for Celery app configuration and factory."""
from __future__ import annotations

import pytest
from unittest.mock import patch


def test_celery_config_defaults():
    """CeleryConfig has sensible defaults for local Redis."""
    from planetgen.orchestration.celery_app import CeleryConfig

    cfg = CeleryConfig()
    assert cfg.broker_url == "redis://localhost:6379/0"
    assert cfg.result_backend == "redis://localhost:6379/1"
    assert cfg.task_serializer == "json"
    assert cfg.result_serializer == "json"
    assert cfg.accept_content == ["json"]
    assert cfg.task_track_started is True
    assert cfg.worker_prefetch_multiplier == 1


def test_celery_config_custom():
    """CeleryConfig accepts custom broker_url and result_backend."""
    from planetgen.orchestration.celery_app import CeleryConfig

    cfg = CeleryConfig(
        broker_url="redis://myhost:6380/2",
        result_backend="redis://myhost:6380/3",
    )
    assert cfg.broker_url == "redis://myhost:6380/2"
    assert cfg.result_backend == "redis://myhost:6380/3"


def test_create_app_without_celery():
    """When Celery is not importable, create_celery_app returns _CeleryStub."""
    from planetgen.orchestration.celery_app import create_celery_app, _CeleryStub

    # Patch the import inside create_celery_app to simulate Celery not installed
    with patch.dict("sys.modules", {"celery": None}):
        app = create_celery_app()
    assert isinstance(app, _CeleryStub)


def test_stub_task_decorator():
    """_CeleryStub.task() decorator registers and wraps functions."""
    from planetgen.orchestration.celery_app import _CeleryStub, CeleryConfig

    stub = _CeleryStub(CeleryConfig())

    @stub.task
    def my_task(x, y):
        return x + y

    assert "my_task" in stub._tasks
    assert callable(my_task)
    assert my_task.name == "my_task"


def test_stub_delay_calls_function():
    """func.delay() on a stub-registered task calls the function directly."""
    from planetgen.orchestration.celery_app import _CeleryStub, CeleryConfig

    stub = _CeleryStub(CeleryConfig())

    @stub.task
    def add(x, y):
        return x + y

    result = add.delay(3, 4)
    assert result == 7


def test_stub_apply_async_calls_function():
    """func.apply_async() on a stub-registered task calls the function directly."""
    from planetgen.orchestration.celery_app import _CeleryStub, CeleryConfig

    stub = _CeleryStub(CeleryConfig())

    @stub.task
    def multiply(x, y):
        return x * y

    result = multiply.apply_async(args=(5, 6))
    assert result == 30
