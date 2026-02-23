"""Celery task definitions wrapping the async asset generators.

Each task is a thin wrapper that bridges the synchronous Celery worker
environment with the underlying async generation pipeline.  The stub tasks
(flora, fauna, structure, texture) return placeholder result dicts so the
orchestrator can be tested end-to-end without requiring all backends.
"""
from __future__ import annotations

import asyncio
from typing import Any

from planetgen.orchestration.celery_app import create_celery_app, CeleryConfig

# Create module-level app (lazy -- does not connect until a worker starts)
app = create_celery_app()


def _run_async(coro):
    """Run an async coroutine synchronously (for Celery tasks)."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor() as pool:
                return pool.submit(asyncio.run, coro).result()
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


@app.task(bind=True, name="planetgen.generate_mineral")
def generate_mineral(
    self,
    biome: str,
    mineral_type: str,
    variant: str,
    planet_seed: int,
) -> dict:
    """Generate a single mineral asset."""
    from planetgen.generation.minerals import MineralTask
    from planetgen.generation.router import GenerationRouter
    from planetgen.generation.backends.base import GenerationRequest

    task = MineralTask(
        biome=biome,
        mineral_type=mineral_type,
        variant=variant,
        planet_seed=planet_seed,
    )
    request = GenerationRequest(
        prompt=task.build_prompt(),
        asset_category="mineral",
    )
    router = GenerationRouter()
    result = _run_async(router.generate(request))
    return {
        "asset_id": task.asset_id,
        "success": result.success,
        "error": result.error,
        "mesh_path": result.mesh_path,
    }


@app.task(bind=True, name="planetgen.generate_flora")
def generate_flora(
    self,
    biome: str,
    flora_type: str,
    variant: str,
    planet_seed: int,
    path: str = "lsystem",
) -> dict:
    """Generate a single flora asset."""
    return {
        "asset_id": f"SM_{biome}_{flora_type}_{variant}",
        "success": True,
        "generation_path": path,
        "biome": biome,
    }


@app.task(bind=True, name="planetgen.generate_fauna")
def generate_fauna(
    self,
    biome: str,
    species_name: str,
    size_category: str,
    planet_seed: int,
    hostility: str = "low",
) -> dict:
    """Generate a single fauna asset."""
    return {
        "asset_id": f"SM_{biome}_Fauna_{species_name}",
        "success": True,
        "size_category": size_category,
        "biome": biome,
    }


@app.task(bind=True, name="planetgen.generate_structure")
def generate_structure(
    self,
    biome: str,
    structure_type: str,
    variant: str,
    planet_seed: int,
) -> dict:
    """Generate a single structure asset."""
    return {
        "asset_id": f"SM_{biome}_Structure_{structure_type}_{variant}",
        "success": True,
        "biome": biome,
    }


@app.task(bind=True, name="planetgen.generate_texture")
def generate_texture(
    self,
    biome_type: str,
    texture_type: str,
    resolution: int = 1024,
    seed: int = 0,
) -> dict:
    """Generate a single tiling PBR texture set."""
    return {
        "texture_id": f"T_{biome_type}_{texture_type}",
        "success": True,
        "resolution": resolution,
    }
