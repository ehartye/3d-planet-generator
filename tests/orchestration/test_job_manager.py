"""Tests for the Planet Job Manager orchestration layer."""
from __future__ import annotations

import pytest
from unittest.mock import patch, MagicMock

from planetgen.spec.schema import PlanetSpec, BiomeSpec


def make_test_spec():
    return PlanetSpec(
        seed=42,
        planet_class="test",
        biomes=[
            BiomeSpec(type="volcanic_badlands", coverage=0.6),
            BiomeSpec(type="frozen_tundra", coverage=0.4),
        ],
        fauna_count=4,
        fauna_hostility="medium",
        mineral_profile=["obsidian", "sulfur"],
    )


# --- JobStatus enum ---


def test_job_status_values():
    """Verify all JobStatus enum values are present."""
    from planetgen.orchestration.job_manager import JobStatus

    assert JobStatus.PENDING.value == "pending"
    assert JobStatus.DECOMPOSING.value == "decomposing"
    assert JobStatus.GENERATING.value == "generating"
    assert JobStatus.VALIDATING.value == "validating"
    assert JobStatus.PACKAGING.value == "packaging"
    assert JobStatus.COMPLETE.value == "complete"
    assert JobStatus.FAILED.value == "failed"


# --- AssetResult defaults ---


def test_asset_result_defaults():
    """Verify AssetResult default field values."""
    from planetgen.orchestration.job_manager import AssetResult

    result = AssetResult(asset_id="SM_Test_A", category="mineral", success=True)
    assert result.asset_id == "SM_Test_A"
    assert result.category == "mineral"
    assert result.success is True
    assert result.error == ""
    assert result.result_data == {}


# --- PlanetJob progress ---


def test_planet_job_progress_zero():
    """Progress is 0.0 when total_tasks is 0."""
    from planetgen.orchestration.job_manager import PlanetJob

    job = PlanetJob(seed=42)
    assert job.progress == 0.0


def test_planet_job_progress_half():
    """Progress is 0.5 when 5 of 10 tasks are complete."""
    from planetgen.orchestration.job_manager import PlanetJob

    job = PlanetJob(seed=42, total_tasks=10, completed_tasks=5)
    assert job.progress == 0.5


# --- PlanetJobManager.decompose_planet ---


def test_decompose_planet_creates_job():
    """decompose_planet returns a PlanetJob with the correct seed."""
    from planetgen.orchestration.job_manager import PlanetJobManager

    manager = PlanetJobManager(use_celery=False)
    spec = make_test_spec()
    job = manager.decompose_planet(spec)

    assert job.seed == 42
    assert job.spec is spec


def test_decompose_planet_counts_tasks():
    """total_tasks is greater than 0 for a valid spec with biomes and minerals."""
    from planetgen.orchestration.job_manager import PlanetJobManager

    manager = PlanetJobManager(use_celery=False)
    spec = make_test_spec()
    job = manager.decompose_planet(spec)

    assert job.total_tasks > 0


# --- PlanetJobManager.get_job ---


def test_get_job_returns_stored():
    """get_job returns the previously decomposed job by seed."""
    from planetgen.orchestration.job_manager import PlanetJobManager

    manager = PlanetJobManager(use_celery=False)
    spec = make_test_spec()
    job = manager.decompose_planet(spec)

    retrieved = manager.get_job(42)
    assert retrieved is job


def test_get_job_unknown_seed():
    """get_job returns None for an unknown seed."""
    from planetgen.orchestration.job_manager import PlanetJobManager

    manager = PlanetJobManager(use_celery=False)
    assert manager.get_job(999) is None


# --- PlanetJobManager.get_task_counts ---


def test_get_task_counts_all_categories():
    """get_task_counts returns dict with minerals, flora, fauna, structures keys."""
    from planetgen.orchestration.job_manager import PlanetJobManager

    manager = PlanetJobManager(use_celery=False)
    spec = make_test_spec()
    counts = manager.get_task_counts(spec)

    assert "minerals" in counts
    assert "flora" in counts
    assert "fauna" in counts
    assert "structures" in counts
    assert all(isinstance(v, int) for v in counts.values())
    # With the test spec, minerals should have tasks (2 minerals x 2 biomes x variants)
    assert counts["minerals"] > 0
    # Fauna count is 4 in the spec
    assert counts["fauna"] > 0


# --- PlanetJobManager.enqueue_tasks (synchronous mode) ---


def test_enqueue_tasks_synchronous():
    """With use_celery=False, tasks run synchronously and results are collected."""
    from planetgen.orchestration.job_manager import PlanetJobManager, JobStatus

    manager = PlanetJobManager(use_celery=False)
    spec = make_test_spec()
    job = manager.decompose_planet(spec)

    # Patch generate_mineral to avoid the real async pipeline
    with patch(
        "planetgen.orchestration.job_manager.generate_mineral",
    ) as mock_mineral:
        mock_mineral.side_effect = lambda *args, **kwargs: {
            "asset_id": "SM_Test_Mineral_A",
            "success": True,
        }

        results = manager.enqueue_tasks(job)

    assert isinstance(results, list)
    assert len(results) > 0
    assert job.completed_tasks > 0
    assert len(job.results) > 0
    # Every result should be a dict
    assert all(isinstance(r, dict) for r in results)
