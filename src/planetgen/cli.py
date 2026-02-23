"""CLI interface for the planet asset generation pipeline.

Provides commands for factory (batch) and designer (interactive) modes
using Python's built-in argparse module.

Subcommands:
    generate  -- Generate a single planet from a seed
    batch     -- Generate multiple planets from a list of seeds
    status    -- Check whether a planet spec exists on disk
    list      -- List all generated planets in the output directory
    preview   -- Show task breakdown for a spec without generating
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

from planetgen.spec.schema import PlanetSpec, BiomeSpec
from planetgen.orchestration.job_manager import PlanetJobManager
from planetgen.storage.planet_store import PlanetStore


# ---------------------------------------------------------------------------
# Helper: create a default PlanetSpec for CLI use
# ---------------------------------------------------------------------------


def _make_default_spec(seed: int, planet_class: str = "random") -> PlanetSpec:
    """Create a simple default PlanetSpec suitable for CLI-driven generation."""
    return PlanetSpec(
        seed=seed,
        planet_class=planet_class,
        biomes=[
            BiomeSpec(type="volcanic_badlands", coverage=0.4),
            BiomeSpec(type="frozen_tundra", coverage=0.35),
            BiomeSpec(type="lush_jungle", coverage=0.25),
        ],
        mineral_profile=["obsidian", "iron", "crystal"],
    )


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------


def cmd_generate(args: argparse.Namespace) -> dict[str, Any]:
    """Generate a single planet.

    Returns a result dict with seed, status, total_tasks, completed_tasks.
    """
    spec = _make_default_spec(args.seed, args.planet_class)
    manager = PlanetJobManager(use_celery=args.use_celery)
    job = manager.decompose_planet(spec)
    manager.enqueue_tasks(job)
    return {
        "seed": job.seed,
        "status": job.status.value,
        "total_tasks": job.total_tasks,
        "completed_tasks": job.completed_tasks,
    }


def cmd_batch(args: argparse.Namespace) -> list[dict[str, Any]]:
    """Generate multiple planets from a list of seeds.

    Calls cmd_generate for each seed and returns a list of result dicts.
    """
    results: list[dict[str, Any]] = []
    for seed in args.seeds:
        single_args = argparse.Namespace(
            seed=seed,
            planet_class=args.planet_class,
            mode="factory",
            output_dir=args.output_dir,
            use_celery=args.use_celery,
        )
        results.append(cmd_generate(single_args))
    return results


def cmd_status(args: argparse.Namespace) -> dict[str, Any]:
    """Check whether a planet spec exists on disk for the given seed.

    Returns dict with seed, found (bool), and planet_class (str or None).
    """
    store = PlanetStore(base_dir=args.output_dir)
    try:
        spec = store.load_spec(args.seed)
        return {
            "seed": args.seed,
            "found": True,
            "planet_class": spec.planet_class,
        }
    except Exception:
        return {
            "seed": args.seed,
            "found": False,
            "planet_class": None,
        }


def cmd_list(args: argparse.Namespace) -> list[int]:
    """List all generated planets in the output directory."""
    store = PlanetStore(base_dir=args.output_dir)
    return store.list_planets()


def cmd_preview(args: argparse.Namespace) -> dict[str, Any]:
    """Show task breakdown for a spec without actually generating assets.

    Returns dict with seed, task_counts, and total.
    """
    spec = _make_default_spec(args.seed, args.planet_class)
    manager = PlanetJobManager(use_celery=False)
    counts = manager.get_task_counts(spec)
    return {
        "seed": args.seed,
        "task_counts": counts,
        "total": sum(counts.values()),
    }


# ---------------------------------------------------------------------------
# Parser construction
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Build the main argument parser with all subcommands."""
    parser = argparse.ArgumentParser(
        prog="planetgen",
        description="Planet asset generation pipeline CLI",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # -- generate --
    gen_parser = subparsers.add_parser("generate", help="Generate a single planet")
    gen_parser.add_argument("seed", type=int, help="Planet seed")
    gen_parser.add_argument(
        "--planet-class", type=str, default="random", help="Planet class"
    )
    gen_parser.add_argument(
        "--mode",
        type=str,
        choices=["factory", "designer"],
        default="factory",
        help="Generation mode",
    )
    gen_parser.add_argument(
        "--output-dir", type=str, default="./planets", help="Output directory"
    )
    gen_parser.add_argument(
        "--use-celery",
        action="store_true",
        default=False,
        help="Use Celery for async task dispatch",
    )

    # -- batch --
    batch_parser = subparsers.add_parser(
        "batch", help="Generate multiple planets from seed list"
    )
    batch_parser.add_argument("seeds", nargs="+", type=int, help="List of seeds")
    batch_parser.add_argument(
        "--planet-class", type=str, default="random", help="Planet class"
    )
    batch_parser.add_argument(
        "--output-dir", type=str, default="./planets", help="Output directory"
    )
    batch_parser.add_argument(
        "--use-celery",
        action="store_true",
        default=False,
        help="Use Celery for async task dispatch",
    )

    # -- status --
    status_parser = subparsers.add_parser(
        "status", help="Check job status for a seed"
    )
    status_parser.add_argument("seed", type=int, help="Planet seed")
    status_parser.add_argument(
        "--output-dir", type=str, default="./planets", help="Output directory"
    )

    # -- list --
    list_parser = subparsers.add_parser("list", help="List all generated planets")
    list_parser.add_argument(
        "--output-dir", type=str, default="./planets", help="Output directory"
    )

    # -- preview --
    preview_parser = subparsers.add_parser(
        "preview", help="Show task breakdown for a spec without generating"
    )
    preview_parser.add_argument("seed", type=int, help="Planet seed")
    preview_parser.add_argument(
        "--planet-class", type=str, default="random", help="Planet class"
    )

    return parser


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

_COMMAND_HANDLERS: dict[str, Any] = {
    "generate": cmd_generate,
    "batch": cmd_batch,
    "status": cmd_status,
    "list": cmd_list,
    "preview": cmd_preview,
}


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments, dispatch to the appropriate handler, and return exit code.

    Returns 0 on success, 1 on error.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 1

    handler = _COMMAND_HANDLERS.get(args.command)
    if handler is None:
        parser.print_help()
        return 1

    try:
        result = handler(args)
        print(result)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
