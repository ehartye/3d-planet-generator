"""Tests for the CLI interface (argparse-based)."""
from __future__ import annotations

import argparse

import pytest
from unittest.mock import patch, MagicMock

from planetgen.cli import (
    build_parser,
    cmd_generate,
    cmd_batch,
    cmd_status,
    cmd_list,
    cmd_preview,
    main,
    _make_default_spec,
)
from planetgen.spec.schema import PlanetSpec


# --- Parser structure ---


def test_build_parser_has_subcommands():
    """Parser exposes generate, batch, status, list, and preview subcommands."""
    parser = build_parser()
    # The parser should have a subparsers action with the expected choices
    subparsers_actions = [
        action
        for action in parser._subparsers._actions
        if isinstance(action, argparse._SubParsersAction)
    ]
    assert len(subparsers_actions) == 1
    choices = subparsers_actions[0].choices
    assert "generate" in choices
    assert "batch" in choices
    assert "status" in choices
    assert "list" in choices
    assert "preview" in choices


# --- Argument parsing ---


def test_parse_generate_args():
    """'generate 42 --planet-class volcanic' parses correctly."""
    parser = build_parser()
    args = parser.parse_args(["generate", "42", "--planet-class", "volcanic"])
    assert args.seed == 42
    assert args.planet_class == "volcanic"
    assert args.mode == "factory"  # default
    assert args.output_dir == "./planets"  # default
    assert args.use_celery is False  # default


def test_parse_batch_args():
    """'batch 1 2 3' parses seeds=[1, 2, 3]."""
    parser = build_parser()
    args = parser.parse_args(["batch", "1", "2", "3"])
    assert args.seeds == [1, 2, 3]
    assert args.planet_class == "random"  # default
    assert args.output_dir == "./planets"  # default


def test_parse_status_args():
    """'status 42' parses seed=42."""
    parser = build_parser()
    args = parser.parse_args(["status", "42"])
    assert args.seed == 42
    assert args.output_dir == "./planets"  # default


# --- _make_default_spec ---


def test_make_default_spec_valid():
    """_make_default_spec returns a valid PlanetSpec with biomes summing to 1.0."""
    spec = _make_default_spec(42, "volcanic")
    assert isinstance(spec, PlanetSpec)
    assert spec.seed == 42
    assert spec.planet_class == "volcanic"
    total_coverage = sum(b.coverage for b in spec.biomes)
    assert abs(total_coverage - 1.0) < 0.01
    assert len(spec.biomes) == 3
    assert len(spec.mineral_profile) > 0


# --- Command handlers ---


def test_cmd_preview_returns_counts():
    """cmd_preview returns dict with task_counts and total."""
    args = argparse.Namespace(seed=42, planet_class="volcanic")
    result = cmd_preview(args)

    assert isinstance(result, dict)
    assert "seed" in result
    assert result["seed"] == 42
    assert "task_counts" in result
    assert isinstance(result["task_counts"], dict)
    assert "total" in result
    assert isinstance(result["total"], int)
    assert result["total"] > 0


def test_cmd_list_with_empty_store(tmp_path):
    """cmd_list returns empty list when no planets exist."""
    args = argparse.Namespace(output_dir=str(tmp_path))
    result = cmd_list(args)
    assert result == []


def test_cmd_generate_returns_result():
    """cmd_generate returns a proper result dict with seed, status, total_tasks, completed_tasks."""
    from planetgen.orchestration.job_manager import PlanetJob, JobStatus

    mock_job = PlanetJob(
        seed=42, total_tasks=10, completed_tasks=10, status=JobStatus.COMPLETE
    )
    with patch("planetgen.cli.PlanetJobManager") as MockManager:
        mock_mgr = MagicMock()
        mock_mgr.decompose_planet.return_value = mock_job
        mock_mgr.enqueue_tasks.return_value = []
        MockManager.return_value = mock_mgr

        args = argparse.Namespace(
            seed=42,
            planet_class="volcanic",
            mode="factory",
            output_dir="./planets",
            use_celery=False,
        )
        result = cmd_generate(args)

    assert result["seed"] == 42
    assert result["status"] == "complete"
    assert result["total_tasks"] == 10
    assert result["completed_tasks"] == 10


def test_cmd_batch_returns_list_of_results():
    """cmd_batch returns a list of result dicts, one per seed."""
    from planetgen.orchestration.job_manager import PlanetJob, JobStatus

    def make_mock_job(spec):
        return PlanetJob(
            seed=spec.seed,
            total_tasks=5,
            completed_tasks=5,
            status=JobStatus.COMPLETE,
        )

    with patch("planetgen.cli.PlanetJobManager") as MockManager:
        mock_mgr = MagicMock()
        mock_mgr.decompose_planet.side_effect = make_mock_job
        mock_mgr.enqueue_tasks.return_value = []
        MockManager.return_value = mock_mgr

        args = argparse.Namespace(
            seeds=[1, 2, 3],
            planet_class="random",
            output_dir="./planets",
            use_celery=False,
        )
        results = cmd_batch(args)

    assert isinstance(results, list)
    assert len(results) == 3
    assert results[0]["seed"] == 1
    assert results[1]["seed"] == 2
    assert results[2]["seed"] == 3


def test_cmd_status_not_found(tmp_path):
    """cmd_status returns found=False when spec does not exist."""
    args = argparse.Namespace(seed=99999, output_dir=str(tmp_path))
    result = cmd_status(args)
    assert result["seed"] == 99999
    assert result["found"] is False
    assert result["planet_class"] is None


# --- main() entry point ---


def test_main_returns_zero():
    """main(['preview', '42']) returns 0."""
    exit_code = main(["preview", "42"])
    assert exit_code == 0


def test_main_returns_zero_for_list(tmp_path):
    """main(['list', '--output-dir', tmp_path]) returns 0."""
    exit_code = main(["list", "--output-dir", str(tmp_path)])
    assert exit_code == 0
