from __future__ import annotations

from datetime import datetime, timezone
from pydantic import BaseModel, Field


class AssetMetadata(BaseModel):
    asset_id: str
    planet_seed: int
    biome: str
    category: str
    poly_count_lod0: int = 0
    texture_res: int = 1024
    generation_method: str = ""
    generation_prompt: str = ""
    clip_score: float | None = None
    approved_by: str | None = None
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
