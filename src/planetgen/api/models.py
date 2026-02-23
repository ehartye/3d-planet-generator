"""Pydantic response and request models for the PlanetGen REST API."""
from __future__ import annotations

from pydantic import BaseModel


class PlanetCreateRequest(BaseModel):
    seed: int
    planet_class: str = "random"


class PlanetStatusResponse(BaseModel):
    seed: int
    status: str
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    progress: float


class AssetResponse(BaseModel):
    asset_id: str
    category: str
    success: bool
    error: str = ""


class AssetActionRequest(BaseModel):
    action: str  # "approve", "reject", "regenerate"


class AssetActionResponse(BaseModel):
    asset_id: str
    action: str
    success: bool
    message: str = ""


class TaskCountsResponse(BaseModel):
    seed: int
    counts: dict[str, int]
    total: int
