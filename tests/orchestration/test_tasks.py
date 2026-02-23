"""Tests for Celery task definitions wrapping async generators."""
from __future__ import annotations

import asyncio
import pytest
from unittest.mock import patch, MagicMock


def test_generate_mineral_task_exists():
    """generate_mineral is a callable task."""
    from planetgen.orchestration.tasks import generate_mineral

    assert callable(generate_mineral)


def test_generate_flora_task_exists():
    """generate_flora is a callable task."""
    from planetgen.orchestration.tasks import generate_flora

    assert callable(generate_flora)


def test_generate_fauna_task_exists():
    """generate_fauna is a callable task."""
    from planetgen.orchestration.tasks import generate_fauna

    assert callable(generate_fauna)


def test_generate_structure_task_exists():
    """generate_structure is a callable task."""
    from planetgen.orchestration.tasks import generate_structure

    assert callable(generate_structure)


def test_generate_texture_task_exists():
    """generate_texture is a callable task."""
    from planetgen.orchestration.tasks import generate_texture

    assert callable(generate_texture)


def test_generate_mineral_returns_dict():
    """generate_mineral returns a dict with asset_id and success keys."""
    from planetgen.orchestration.tasks import generate_mineral
    from planetgen.generation.backends.base import GenerationResult

    mock_result = GenerationResult(success=True, mesh_path="/out/test.glb")

    with patch(
        "planetgen.orchestration.tasks._run_async", return_value=mock_result
    ):
        with patch("planetgen.generation.router.GenerationRouter"):
            # bind=True means first arg is self (the task instance); use None for stub
            result = generate_mineral(None, "volcanic", "obsidian", "A", 42)

    assert isinstance(result, dict)
    assert result["success"] is True
    assert "asset_id" in result
    assert "mesh_path" in result


def test_generate_flora_stub_returns_dict():
    """Flora stub task returns expected dict structure."""
    from planetgen.orchestration.tasks import generate_flora

    result = generate_flora(None, "tropical", "fern", "A", 42, path="lsystem")

    assert isinstance(result, dict)
    assert result["success"] is True
    assert result["asset_id"] == "SM_tropical_fern_A"
    assert result["generation_path"] == "lsystem"
    assert result["biome"] == "tropical"


def test_generate_fauna_stub_returns_dict():
    """Fauna stub task returns expected dict structure."""
    from planetgen.orchestration.tasks import generate_fauna

    result = generate_fauna(None, "desert", "sandworm", "large", 42, hostility="high")

    assert isinstance(result, dict)
    assert result["success"] is True
    assert result["asset_id"] == "SM_desert_Fauna_sandworm"
    assert result["size_category"] == "large"
    assert result["biome"] == "desert"


def test_run_async_helper():
    """_run_async can run a simple coroutine to completion."""
    from planetgen.orchestration.tasks import _run_async

    async def add_async(a, b):
        return a + b

    result = _run_async(add_async(2, 3))
    assert result == 5
