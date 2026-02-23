"""FastAPI application for the PlanetGen designer-mode REST API."""
from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException

from planetgen.api.models import (
    AssetActionRequest,
    AssetActionResponse,
    AssetResponse,
    PlanetCreateRequest,
    PlanetStatusResponse,
    TaskCountsResponse,
)
from planetgen.cli import _make_default_spec
from planetgen.orchestration.job_manager import PlanetJobManager

app = FastAPI(title="PlanetGen API", version="0.1.0")

# In-memory job manager (in production this would be injected via settings)
_manager = PlanetJobManager(use_celery=False)


def get_manager() -> PlanetJobManager:
    """Return the shared PlanetJobManager instance.

    Extracted as a dependency so tests can override it via
    ``app.dependency_overrides[get_manager]``.
    """
    return _manager


@app.post("/planets", response_model=PlanetStatusResponse)
def create_planet(
    request: PlanetCreateRequest,
    manager: PlanetJobManager = Depends(get_manager),
):
    """Create and start generating a new planet."""
    spec = _make_default_spec(request.seed, request.planet_class)
    job = manager.decompose_planet(spec)
    manager.enqueue_tasks(job)
    return PlanetStatusResponse(
        seed=job.seed,
        status=job.status.value,
        total_tasks=job.total_tasks,
        completed_tasks=job.completed_tasks,
        failed_tasks=job.failed_tasks,
        progress=job.progress,
    )


@app.get("/planets/{seed}", response_model=PlanetStatusResponse)
def get_planet_status(
    seed: int,
    manager: PlanetJobManager = Depends(get_manager),
):
    """Get the status of a planet generation job."""
    job = manager.get_job(seed)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Planet {seed} not found")
    return PlanetStatusResponse(
        seed=job.seed,
        status=job.status.value,
        total_tasks=job.total_tasks,
        completed_tasks=job.completed_tasks,
        failed_tasks=job.failed_tasks,
        progress=job.progress,
    )


@app.get("/planets/{seed}/assets", response_model=list[AssetResponse])
def list_assets(
    seed: int,
    manager: PlanetJobManager = Depends(get_manager),
):
    """List all assets for a planet."""
    job = manager.get_job(seed)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Planet {seed} not found")
    return [
        AssetResponse(
            asset_id=r.asset_id,
            category=r.category,
            success=r.success,
            error=r.error,
        )
        for r in job.results
    ]


@app.post(
    "/planets/{seed}/assets/{asset_id}/action",
    response_model=AssetActionResponse,
)
def asset_action(
    seed: int,
    asset_id: str,
    request: AssetActionRequest,
    manager: PlanetJobManager = Depends(get_manager),
):
    """Approve, reject, or regenerate an asset."""
    job = manager.get_job(seed)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Planet {seed} not found")

    # Find the asset
    asset = next((r for r in job.results if r.asset_id == asset_id), None)
    if asset is None:
        raise HTTPException(status_code=404, detail=f"Asset {asset_id} not found")

    if request.action not in ("approve", "reject", "regenerate"):
        raise HTTPException(
            status_code=400, detail=f"Invalid action: {request.action}"
        )

    # For now, just acknowledge the action
    # (actual implementation would trigger regeneration etc.)
    return AssetActionResponse(
        asset_id=asset_id,
        action=request.action,
        success=True,
        message=f"Asset {asset_id} {request.action}d successfully",
    )


@app.get("/planets/{seed}/preview", response_model=TaskCountsResponse)
def preview_planet(
    seed: int,
    planet_class: str = "random",
    manager: PlanetJobManager = Depends(get_manager),
):
    """Preview task breakdown for a planet without generating."""
    spec = _make_default_spec(seed, planet_class)
    counts = manager.get_task_counts(spec)
    total = sum(counts.values())
    return TaskCountsResponse(seed=seed, counts=counts, total=total)
