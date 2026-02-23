import json
import pytest
from planetgen.spec.schema import (
    PlanetSpec, BiomeSpec, ColorPalette, TerrainParams,
)


def test_planet_spec_from_dict():
    data = {
        "seed": 8472910,
        "planet_class": "volcanic_jungle",
        "star_distance_au": 0.8,
        "gravity_g": 1.3,
        "atmosphere": "thick_toxic",
        "biomes": [
            {"type": "volcanic_badlands", "coverage": 0.30, "elevation": "high"},
            {"type": "bioluminescent_jungle", "coverage": 0.50, "elevation": "low"},
            {"type": "crystal_fields", "coverage": 0.20, "elevation": "mid"},
        ],
        "flora_density": "dense",
        "fauna_hostility": "high",
        "fauna_count": 12,
        "mineral_profile": ["sulfur", "obsidian"],
        "color_palette": {
            "primary_hue_range": [270, 320],
            "secondary_hue_range": [160, 200],
            "saturation_range": [0.4, 0.9],
            "value_range": [0.2, 0.8],
        },
        "terrain_params": {
            "roughness": 0.7,
            "erosion_intensity": 0.4,
            "tectonic_activity": "high",
            "water_level": 0.25,
        },
    }
    spec = PlanetSpec.model_validate(data)
    assert spec.seed == 8472910
    assert len(spec.biomes) == 3
    assert spec.biomes[0].type == "volcanic_badlands"
    assert spec.color_palette.primary_hue_range == [270, 320]


def test_planet_spec_biome_coverage_must_sum_to_1():
    data = {
        "seed": 1,
        "planet_class": "test",
        "biomes": [
            {"type": "a", "coverage": 0.5, "elevation": "low"},
            {"type": "b", "coverage": 0.3, "elevation": "high"},
        ],
    }
    with pytest.raises(ValueError, match="[Cc]overage"):
        PlanetSpec.model_validate(data)


def test_planet_spec_serializes_to_json():
    spec = PlanetSpec(
        seed=42,
        planet_class="desert",
        biomes=[BiomeSpec(type="sand_dunes", coverage=1.0, elevation="low")],
    )
    j = spec.model_dump_json()
    parsed = json.loads(j)
    assert parsed["seed"] == 42
    assert parsed["biomes"][0]["type"] == "sand_dunes"


def test_planet_spec_defaults():
    spec = PlanetSpec(
        seed=1,
        planet_class="test",
        biomes=[BiomeSpec(type="default", coverage=1.0, elevation="low")],
    )
    assert spec.flora_density == "medium"
    assert spec.fauna_hostility == "low"
    assert spec.fauna_count == 8
    assert spec.gravity_g == 1.0
