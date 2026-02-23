from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, model_validator


class BiomeSpec(BaseModel):
    type: str
    coverage: float = Field(ge=0.0, le=1.0)
    elevation: Literal["sea_level", "low", "mid", "high"] = "low"


class ColorPalette(BaseModel):
    primary_hue_range: list[float] = Field(default=[0, 360])
    secondary_hue_range: list[float] = Field(default=[0, 360])
    saturation_range: list[float] = Field(default=[0.3, 0.8])
    value_range: list[float] = Field(default=[0.3, 0.9])


class TerrainParams(BaseModel):
    roughness: float = Field(default=0.5, ge=0.0, le=1.0)
    erosion_intensity: float = Field(default=0.3, ge=0.0, le=1.0)
    tectonic_activity: Literal["none", "low", "medium", "high"] = "medium"
    water_level: float = Field(default=0.3, ge=0.0, le=1.0)


class PlanetSpec(BaseModel):
    seed: int
    planet_class: str
    star_distance_au: float = 1.0
    gravity_g: float = 1.0
    atmosphere: str = "standard"

    biomes: list[BiomeSpec]

    flora_density: Literal["sparse", "medium", "dense"] = "medium"
    fauna_hostility: Literal["none", "low", "medium", "high"] = "low"
    fauna_count: int = Field(default=8, ge=0, le=30)
    mineral_profile: list[str] = Field(default_factory=list)

    color_palette: ColorPalette = Field(default_factory=ColorPalette)
    terrain_params: TerrainParams = Field(default_factory=TerrainParams)

    @model_validator(mode="after")
    def check_biome_coverage(self) -> PlanetSpec:
        total = sum(b.coverage for b in self.biomes)
        if abs(total - 1.0) > 0.01:
            raise ValueError(
                f"Biome coverage must sum to 1.0, got {total:.3f}"
            )
        return self
