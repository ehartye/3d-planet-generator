# Planet Generation Pipeline — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an AI-powered planet asset generation pipeline that outputs Unreal-ready FBX + PBR asset packages, driven by procedural terrain/biomes and AI-generated 3D assets.

**Architecture:** Python orchestrator with Celery task queue. Procedural terrain via FastNoise2 + custom climate/biome simulation. AI asset generation via ComfyUI (2D/textures), TRELLIS.2/Tripo (3D), CHORD (PBR). Blender headless for mesh post-processing and validation. All output as FBX + PBR texture packages per planet.

**Tech Stack:** Python 3.12+, FastAPI, Celery + Redis, Blender 4.x (headless via bpy), FastNoise2, ComfyUI, FLUX.1, TRELLIS.2, CHORD, Tripo v3 API, Claude API, PostgreSQL/SQLite, Pydantic, pytest.

**Design Doc:** `docs/plans/2026-02-23-planet-generation-pipeline-design.md`

---

## Phasing Strategy

Build incrementally, proving the full pipeline end-to-end with the simplest asset category first (minerals/rocks), then add complexity.

| Phase | What | Proves |
|---|---|---|
| 0 | Project scaffolding | Dev environment works |
| 1 | Planet spec system | Schema generation + LLM integration |
| 2 | Procedural terrain + biomes | Noise, climate sim, Whittaker, WFC |
| 3 | Mineral/rock pipeline | Full AI generation → validation → export (simplest category) |
| 4 | Texture generation pipeline | ComfyUI + FLUX + CHORD PBR |
| 5 | Flora generation | L-systems + AI hybrid path |
| 6 | Structure generation | Full AI with concept art path |
| 7 | Fauna generation | Hardest category, CLIP curation |
| 8 | Orchestration | Celery queue, factory + designer modes |
| 9 | Unreal export packaging | Manifest, import tooling, full planet package |

---

## Phase 0: Project Scaffolding

### Task 0.1: Initialize Python Project

**Files:**
- Create: `pyproject.toml`
- Create: `src/planetgen/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `.gitignore`

**Step 1: Create pyproject.toml**

```toml
[project]
name = "planetgen"
version = "0.1.0"
description = "AI-powered planet asset generation pipeline"
requires-python = ">=3.12"
dependencies = [
    "pydantic>=2.0",
    "pyyaml>=6.0",
    "pillow>=10.0",
    "numpy>=1.26",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-cov>=5.0",
    "ruff>=0.4",
]
api = [
    "fastapi>=0.110",
    "uvicorn>=0.29",
    "celery[redis]>=5.4",
]
ai = [
    "anthropic>=0.40",
    "httpx>=0.27",
    "open-clip-torch>=2.26",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]

[tool.ruff]
target-version = "py312"
line-length = 100
```

**Step 2: Create .gitignore**

```
__pycache__/
*.pyc
.venv/
*.egg-info/
dist/
build/
.env
planets/
*.fbx
*.blend1
.ruff_cache/
```

**Step 3: Create package init and test conftest**

`src/planetgen/__init__.py` — empty file.

`tests/__init__.py` — empty file.

`tests/conftest.py`:
```python
import pytest
from pathlib import Path


@pytest.fixture
def tmp_planet_dir(tmp_path):
    """Temporary directory structured like a planet output folder."""
    dirs = ["terrain", "assets/flora", "assets/fauna", "assets/minerals",
            "assets/structures", "assets/scatter", "materials/terrain",
            "previews", "unreal_import"]
    for d in dirs:
        (tmp_path / d).mkdir(parents=True)
    return tmp_path


@pytest.fixture
def sample_seed():
    return 8472910
```

**Step 4: Create virtual environment and install**

Run: `python -m venv .venv && source .venv/Scripts/activate && pip install -e ".[dev]"`
Expected: Clean install, no errors.

**Step 5: Verify pytest works**

Run: `pytest --co`
Expected: "no tests ran" (collected 0 items) — confirms pytest finds test directory.

**Step 6: Commit**

```bash
git add pyproject.toml .gitignore src/ tests/
git commit -m "feat: initialize Python project scaffolding"
```

---

### Task 0.2: Create Configuration System

**Files:**
- Create: `config/default.yaml`
- Create: `config/asset_budgets.yaml`
- Create: `src/planetgen/config.py`
- Test: `tests/test_config.py`

**Step 1: Write config files**

`config/default.yaml`:
```yaml
generation:
  planets_dir: "./planets"
  max_retries: 2
  clip_threshold_approve: 0.75
  clip_threshold_review: 0.60
  palette_compliance_min: 0.85

backends:
  local:
    comfyui_url: "http://localhost:8188"
    blender_path: "blender"
    trellis_model: "microsoft/TRELLIS.2-4B"
  cloud:
    tripo_api_url: "https://api.tripo3d.ai/v2"
    replicate_api_url: "https://api.replicate.com/v1"
    bfl_api_url: "https://api.bfl.ai/v1"
    claude_model: "claude-sonnet-4-6"

routing:
  textures: "local"
  flora_simple: "local"
  flora_complex: "cloud"
  fauna: "cloud"
  minerals: "cloud"
  structures: "cloud"
  fallback: "local"
```

`config/asset_budgets.yaml`:
```yaml
poly_budgets:
  flora_simple:
    lod0: 2000
    lod1: 1000
  flora_complex:
    lod0: 8000
    lod1: 4000
    lod2: 2000
  fauna:
    lod0: 20000
    lod1: 10000
    lod2: 5000
  mineral:
    lod0: 2000
    lod1: 1000
  mineral_hero:
    lod0: 5000
    lod1: 2500
  structure:
    lod0: 15000
    lod1: 7500
    lod2: 3750
  scatter:
    lod0: 500
    lod1: 250

texture_budgets:
  flora: 1024
  fauna: 2048
  mineral: 1024
  structure: 2048
  scatter: 512
  terrain_tile: 2048

bounding_boxes:  # max dimensions in meters (x, y, z)
  flora_simple: [2, 2, 4]
  flora_complex: [4, 4, 12]
  fauna: [4, 4, 4]
  mineral: [3, 3, 3]
  structure: [8, 8, 6]
  scatter: [1, 1, 1]
```

**Step 2: Write the failing test**

`tests/test_config.py`:
```python
from planetgen.config import load_config, load_asset_budgets


def test_load_config_returns_generation_section():
    cfg = load_config()
    assert cfg.generation.max_retries == 2
    assert cfg.generation.clip_threshold_approve == 0.75


def test_load_config_returns_backend_urls():
    cfg = load_config()
    assert "localhost" in cfg.backends.local.comfyui_url
    assert "tripo" in cfg.backends.cloud.tripo_api_url


def test_load_asset_budgets():
    budgets = load_asset_budgets()
    assert budgets.poly_budgets["mineral"].lod0 == 2000
    assert budgets.texture_budgets["fauna"] == 2048
    assert budgets.bounding_boxes["scatter"] == [1, 1, 1]
```

**Step 3: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'planetgen.config'`

**Step 4: Write minimal implementation**

`src/planetgen/config.py`:
```python
from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass, field

import yaml


_CONFIG_DIR = Path(__file__).resolve().parent.parent.parent / "config"


@dataclass
class LocalBackends:
    comfyui_url: str = ""
    blender_path: str = "blender"
    trellis_model: str = ""


@dataclass
class CloudBackends:
    tripo_api_url: str = ""
    replicate_api_url: str = ""
    bfl_api_url: str = ""
    claude_model: str = "claude-sonnet-4-6"


@dataclass
class Backends:
    local: LocalBackends = field(default_factory=LocalBackends)
    cloud: CloudBackends = field(default_factory=CloudBackends)


@dataclass
class GenerationConfig:
    planets_dir: str = "./planets"
    max_retries: int = 2
    clip_threshold_approve: float = 0.75
    clip_threshold_review: float = 0.60
    palette_compliance_min: float = 0.85


@dataclass
class RoutingConfig:
    textures: str = "local"
    flora_simple: str = "local"
    flora_complex: str = "cloud"
    fauna: str = "cloud"
    minerals: str = "cloud"
    structures: str = "cloud"
    fallback: str = "local"


@dataclass
class AppConfig:
    generation: GenerationConfig = field(default_factory=GenerationConfig)
    backends: Backends = field(default_factory=Backends)
    routing: RoutingConfig = field(default_factory=RoutingConfig)


@dataclass
class PolyBudget:
    lod0: int = 0
    lod1: int = 0
    lod2: int | None = None


@dataclass
class AssetBudgets:
    poly_budgets: dict[str, PolyBudget] = field(default_factory=dict)
    texture_budgets: dict[str, int] = field(default_factory=dict)
    bounding_boxes: dict[str, list[float]] = field(default_factory=dict)


def load_config(path: Path | None = None) -> AppConfig:
    path = path or _CONFIG_DIR / "default.yaml"
    with open(path) as f:
        raw = yaml.safe_load(f)

    gen = raw.get("generation", {})
    backends = raw.get("backends", {})
    routing = raw.get("routing", {})

    return AppConfig(
        generation=GenerationConfig(**gen),
        backends=Backends(
            local=LocalBackends(**backends.get("local", {})),
            cloud=CloudBackends(**backends.get("cloud", {})),
        ),
        routing=RoutingConfig(**routing),
    )


def load_asset_budgets(path: Path | None = None) -> AssetBudgets:
    path = path or _CONFIG_DIR / "asset_budgets.yaml"
    with open(path) as f:
        raw = yaml.safe_load(f)

    poly = {}
    for name, vals in raw.get("poly_budgets", {}).items():
        poly[name] = PolyBudget(**vals)

    return AssetBudgets(
        poly_budgets=poly,
        texture_budgets=raw.get("texture_budgets", {}),
        bounding_boxes=raw.get("bounding_boxes", {}),
    )
```

**Step 5: Run tests to verify they pass**

Run: `pytest tests/test_config.py -v`
Expected: 3 passed.

**Step 6: Commit**

```bash
git add config/ src/planetgen/config.py tests/test_config.py
git commit -m "feat: add configuration system with YAML loading"
```

---

### Task 0.3: Create Package Directory Structure

**Files:**
- Create all subpackage `__init__.py` files per the design

**Step 1: Create all subpackages**

```
src/planetgen/
├── __init__.py           (exists)
├── config.py             (exists)
├── spec/
│   └── __init__.py
├── terrain/
│   └── __init__.py
├── biomes/
│   └── __init__.py
├── generation/
│   ├── __init__.py
│   └── backends/
│       └── __init__.py
├── textures/
│   └── __init__.py
├── validation/
│   └── __init__.py
├── curation/
│   └── __init__.py
├── postprocess/
│   └── __init__.py
├── orchestrator/
│   └── __init__.py
├── storage/
│   └── __init__.py
└── api/
    └── __init__.py
```

All `__init__.py` files are empty.

Also create:
- `blender_scripts/` — empty directory with `.gitkeep`
- `comfyui_workflows/` — empty directory with `.gitkeep`

**Step 2: Commit**

```bash
git add src/ blender_scripts/ comfyui_workflows/
git commit -m "feat: create package directory structure"
```

---

## Phase 1: Planet Specification System

### Task 1.1: Define Planet Schema (Pydantic Models)

**Files:**
- Create: `src/planetgen/spec/schema.py`
- Test: `tests/spec/test_schema.py`

**Step 1: Write the failing tests**

`tests/spec/__init__.py` — empty.

`tests/spec/test_schema.py`:
```python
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/spec/test_schema.py -v`
Expected: FAIL — `ModuleNotFoundError`

**Step 3: Write implementation**

`src/planetgen/spec/schema.py`:
```python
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
```

**Step 4: Run tests**

Run: `pytest tests/spec/test_schema.py -v`
Expected: 4 passed.

**Step 5: Commit**

```bash
git add src/planetgen/spec/ tests/spec/
git commit -m "feat: add planet specification schema with Pydantic models"
```

---

### Task 1.2: Seed-Based Spec Generator

**Files:**
- Create: `src/planetgen/spec/seed_generator.py`
- Test: `tests/spec/test_seed_generator.py`

**Step 1: Write the failing tests**

`tests/spec/test_seed_generator.py`:
```python
from planetgen.spec.seed_generator import generate_spec_from_seed
from planetgen.spec.schema import PlanetSpec


def test_same_seed_produces_same_spec():
    spec1 = generate_spec_from_seed(42)
    spec2 = generate_spec_from_seed(42)
    assert spec1.model_dump() == spec2.model_dump()


def test_different_seeds_produce_different_specs():
    spec1 = generate_spec_from_seed(42)
    spec2 = generate_spec_from_seed(43)
    assert spec1.planet_class != spec2.planet_class or spec1.biomes != spec2.biomes


def test_generated_spec_is_valid():
    spec = generate_spec_from_seed(12345)
    assert isinstance(spec, PlanetSpec)
    assert len(spec.biomes) >= 2
    assert len(spec.biomes) <= 5
    coverage = sum(b.coverage for b in spec.biomes)
    assert abs(coverage - 1.0) < 0.01


def test_generated_spec_has_minerals():
    spec = generate_spec_from_seed(99999)
    assert len(spec.mineral_profile) >= 2


def test_generated_spec_has_valid_palette():
    spec = generate_spec_from_seed(77777)
    p = spec.color_palette
    assert p.primary_hue_range[0] < p.primary_hue_range[1]
    assert 0 <= p.saturation_range[0] <= p.saturation_range[1] <= 1
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/spec/test_seed_generator.py -v`
Expected: FAIL — `ModuleNotFoundError`

**Step 3: Write implementation**

`src/planetgen/spec/seed_generator.py`:
```python
from __future__ import annotations

import random

from planetgen.spec.schema import (
    PlanetSpec, BiomeSpec, ColorPalette, TerrainParams,
)


# Registries — extensible catalogs of valid types
PLANET_CLASSES = [
    "volcanic", "frozen", "desert", "lush", "oceanic", "crystal",
    "toxic", "barren", "fungal", "metallic",
]

BIOME_TYPES = {
    "volcanic": ["lava_fields", "volcanic_badlands", "ash_wastes", "magma_caves", "obsidian_flats"],
    "frozen": ["ice_plains", "frozen_tundra", "glacier_valleys", "snow_peaks", "frost_caverns"],
    "desert": ["sand_dunes", "rocky_desert", "salt_flats", "canyon_lands", "oasis_valleys"],
    "lush": ["dense_jungle", "temperate_forest", "meadow_plains", "river_deltas", "moss_groves"],
    "oceanic": ["shallow_reefs", "deep_ocean", "coastal_cliffs", "kelp_forests", "volcanic_vents"],
    "crystal": ["crystal_fields", "gem_caverns", "prism_peaks", "quartz_desert", "resonance_plains"],
    "toxic": ["acid_bogs", "spore_wastes", "gas_vents", "corrosive_flats", "miasma_jungle"],
    "barren": ["dust_plains", "crater_fields", "dead_riverbeds", "shattered_rock", "void_flats"],
    "fungal": ["mushroom_forest", "spore_meadows", "mycelium_caves", "biolum_swamp", "cap_canopy"],
    "metallic": ["iron_dunes", "rust_canyons", "alloy_plains", "scrap_fields", "magnetic_peaks"],
}

MINERAL_POOLS = {
    "volcanic": ["sulfur", "obsidian", "basite", "pyrite", "volcanic_glass", "magma_crystal"],
    "frozen": ["ice_crystal", "permafrost_ore", "cryo_gem", "frost_iron", "glacial_salt"],
    "desert": ["sandite", "sun_crystal", "dry_mineral", "dust_iron", "heat_stone"],
    "lush": ["verdite", "moss_agate", "river_gold", "life_crystal", "amber"],
    "oceanic": ["pearl", "coral_gem", "sea_salt", "deep_iron", "trench_crystal"],
    "crystal": ["luminite_crystal", "prism_shard", "resonance_gem", "clear_quartz", "rainbow_ore"],
    "toxic": ["venom_crystal", "acid_ore", "spore_mineral", "corrosive_salt", "toxic_gem"],
    "barren": ["dead_rock", "void_mineral", "dust_ore", "ancient_fossil", "meteor_iron"],
    "fungal": ["spore_crystal", "mycelium_ore", "biolum_gem", "decay_mineral", "cap_stone"],
    "metallic": ["raw_iron", "alloy_ore", "magnetic_crystal", "rust_gem", "conductor_ore"],
}

ATMOSPHERES = ["thin", "standard", "thick", "thick_toxic", "corrosive", "none"]
ELEVATIONS = ["sea_level", "low", "mid", "high"]
DENSITIES = ["sparse", "medium", "dense"]
HOSTILITIES = ["none", "low", "medium", "high"]
TECTONIC_LEVELS = ["none", "low", "medium", "high"]


def generate_spec_from_seed(seed: int) -> PlanetSpec:
    rng = random.Random(seed)

    planet_class = rng.choice(PLANET_CLASSES)

    # Generate 2-5 biomes
    num_biomes = rng.randint(2, 5)
    biome_pool = BIOME_TYPES[planet_class]
    chosen_biomes = rng.sample(biome_pool, min(num_biomes, len(biome_pool)))

    # Generate coverage that sums to 1.0
    raw_weights = [rng.random() for _ in chosen_biomes]
    total_weight = sum(raw_weights)
    coverages = [round(w / total_weight, 2) for w in raw_weights]
    # Fix rounding to ensure sum is exactly 1.0
    coverages[-1] = round(1.0 - sum(coverages[:-1]), 2)

    biomes = [
        BiomeSpec(
            type=biome_type,
            coverage=coverage,
            elevation=rng.choice(ELEVATIONS),
        )
        for biome_type, coverage in zip(chosen_biomes, coverages)
    ]

    # Minerals: 3-6 from the planet class pool
    mineral_pool = MINERAL_POOLS[planet_class]
    minerals = rng.sample(mineral_pool, min(rng.randint(3, 6), len(mineral_pool)))

    # Color palette: hue based on planet class
    base_hue = rng.uniform(0, 360)
    hue_spread = rng.uniform(20, 60)
    secondary_offset = rng.uniform(90, 180)

    palette = ColorPalette(
        primary_hue_range=[round(base_hue, 1), round(base_hue + hue_spread, 1)],
        secondary_hue_range=[
            round((base_hue + secondary_offset) % 360, 1),
            round((base_hue + secondary_offset + hue_spread) % 360, 1),
        ],
        saturation_range=[round(rng.uniform(0.2, 0.5), 2), round(rng.uniform(0.6, 0.95), 2)],
        value_range=[round(rng.uniform(0.15, 0.4), 2), round(rng.uniform(0.6, 0.9), 2)],
    )

    terrain = TerrainParams(
        roughness=round(rng.uniform(0.2, 0.9), 2),
        erosion_intensity=round(rng.uniform(0.1, 0.8), 2),
        tectonic_activity=rng.choice(TECTONIC_LEVELS),
        water_level=round(rng.uniform(0.0, 0.6), 2),
    )

    return PlanetSpec(
        seed=seed,
        planet_class=planet_class,
        star_distance_au=round(rng.uniform(0.3, 3.0), 2),
        gravity_g=round(rng.uniform(0.4, 2.5), 2),
        atmosphere=rng.choice(ATMOSPHERES),
        biomes=biomes,
        flora_density=rng.choice(DENSITIES),
        fauna_hostility=rng.choice(HOSTILITIES),
        fauna_count=rng.randint(4, 20),
        mineral_profile=minerals,
        color_palette=palette,
        terrain_params=terrain,
    )
```

**Step 4: Run tests**

Run: `pytest tests/spec/test_seed_generator.py -v`
Expected: 5 passed.

**Step 5: Commit**

```bash
git add src/planetgen/spec/ tests/spec/
git commit -m "feat: add deterministic seed-to-spec generator with biome/mineral registries"
```

---

### Task 1.3: LLM-Based Spec Generator

**Files:**
- Create: `src/planetgen/spec/llm_generator.py`
- Test: `tests/spec/test_llm_generator.py`

**Step 1: Write the failing tests**

`tests/spec/test_llm_generator.py`:
```python
import json
import pytest
from unittest.mock import AsyncMock, patch
from planetgen.spec.llm_generator import generate_spec_from_description, build_prompt
from planetgen.spec.schema import PlanetSpec


def test_build_prompt_includes_description():
    prompt = build_prompt("A volcanic world with crystal spires")
    assert "volcanic" in prompt.lower()
    assert "crystal" in prompt.lower()
    assert "PlanetSpec" in prompt or "schema" in prompt.lower()


@pytest.mark.asyncio
async def test_generate_spec_from_description_parses_llm_response():
    mock_spec = {
        "seed": 1234,
        "planet_class": "volcanic",
        "biomes": [
            {"type": "lava_fields", "coverage": 0.6, "elevation": "low"},
            {"type": "crystal_fields", "coverage": 0.4, "elevation": "high"},
        ],
    }

    mock_client = AsyncMock()
    mock_client.messages.create.return_value = AsyncMock(
        content=[AsyncMock(text=json.dumps(mock_spec))]
    )

    with patch("planetgen.spec.llm_generator._get_client", return_value=mock_client):
        spec = await generate_spec_from_description(
            "A volcanic world with crystal spires", seed=1234
        )

    assert isinstance(spec, PlanetSpec)
    assert spec.seed == 1234
    assert spec.planet_class == "volcanic"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/spec/test_llm_generator.py -v`
Expected: FAIL

**Step 3: Write implementation**

`src/planetgen/spec/llm_generator.py`:
```python
from __future__ import annotations

import json
import os

from planetgen.spec.schema import PlanetSpec


def _get_client():
    from anthropic import AsyncAnthropic
    return AsyncAnthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))


def build_prompt(description: str) -> str:
    schema_json = json.dumps(PlanetSpec.model_json_schema(), indent=2)
    return f"""Generate a PlanetSpec JSON for the following planet description.

Description: {description}

The output must be valid JSON matching this schema:
{schema_json}

Rules:
- Biome coverages must sum to exactly 1.0
- Choose 2-5 biomes that fit the description
- Pick a color palette that matches the planet's mood
- Include 3-6 minerals appropriate to the planet type
- The seed field will be provided separately — use 0 as placeholder

Return ONLY the JSON object, no markdown fences or explanation."""


async def generate_spec_from_description(
    description: str,
    seed: int,
    model: str = "claude-sonnet-4-6",
) -> PlanetSpec:
    client = _get_client()
    prompt = build_prompt(description)

    response = await client.messages.create(
        model=model,
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = response.content[0].text
    # Strip markdown fences if present
    if raw_text.startswith("```"):
        raw_text = raw_text.split("\n", 1)[1].rsplit("```", 1)[0]

    data = json.loads(raw_text)
    data["seed"] = seed
    return PlanetSpec.model_validate(data)
```

**Step 4: Run tests**

Run: `pip install pytest-asyncio anthropic && pytest tests/spec/test_llm_generator.py -v`
Expected: 2 passed.

**Step 5: Commit**

```bash
git add src/planetgen/spec/ tests/spec/
git commit -m "feat: add LLM-based planet spec generator with Claude API"
```

---

## Phase 2: Procedural Terrain & Biomes

### Task 2.1: Noise-Based Heightmap Generation

**Files:**
- Create: `src/planetgen/terrain/heightmap.py`
- Test: `tests/terrain/test_heightmap.py`

**Step 1: Write the failing tests**

`tests/terrain/__init__.py` — empty.

`tests/terrain/test_heightmap.py`:
```python
import numpy as np
from planetgen.terrain.heightmap import generate_heightmap


def test_heightmap_shape():
    hmap = generate_heightmap(seed=42, width=256, height=256)
    assert hmap.shape == (256, 256)
    assert hmap.dtype == np.float32


def test_heightmap_range():
    hmap = generate_heightmap(seed=42, width=256, height=256)
    assert hmap.min() >= 0.0
    assert hmap.max() <= 1.0


def test_heightmap_deterministic():
    h1 = generate_heightmap(seed=42, width=128, height=128)
    h2 = generate_heightmap(seed=42, width=128, height=128)
    np.testing.assert_array_equal(h1, h2)


def test_heightmap_different_seeds():
    h1 = generate_heightmap(seed=42, width=128, height=128)
    h2 = generate_heightmap(seed=43, width=128, height=128)
    assert not np.array_equal(h1, h2)


def test_heightmap_roughness_affects_output():
    smooth = generate_heightmap(seed=42, width=128, height=128, roughness=0.2)
    rough = generate_heightmap(seed=42, width=128, height=128, roughness=0.9)
    # Rougher terrain has more variance
    assert np.std(rough) > np.std(smooth) * 0.5
```

**Step 2: Run to verify failure**

Run: `pytest tests/terrain/test_heightmap.py -v`
Expected: FAIL

**Step 3: Write implementation**

Uses numpy-based simplex noise (pure Python fallback — FastNoise2 integration comes later as optimization).

`src/planetgen/terrain/heightmap.py`:
```python
from __future__ import annotations

import numpy as np


def _simplex_octave(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    """Simple hash-based value noise as a pure-Python fallback.

    For production, replace with FastNoise2 bindings.
    """
    rng = np.random.RandomState(seed)
    # Generate a permutation table
    perm = rng.permutation(512).astype(np.int32)
    perm = np.concatenate([perm, perm])  # wrap-around

    xi = x.astype(np.int32)
    yi = y.astype(np.int32)
    xf = x - xi
    yf = y - yi

    # Smoothstep
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)

    # Hash corners
    aa = perm[perm[xi % 256] + yi % 256]
    ab = perm[perm[xi % 256] + (yi + 1) % 256]
    ba = perm[perm[(xi + 1) % 256] + yi % 256]
    bb = perm[perm[(xi + 1) % 256] + (yi + 1) % 256]

    # Convert hashes to gradients [-1, 1]
    g = lambda h: (h % 256) / 128.0 - 1.0

    # Bilinear interpolation
    x1 = g(aa) * (1 - u) + g(ba) * u
    x2 = g(ab) * (1 - u) + g(bb) * u
    return x1 * (1 - v) + x2 * v


def generate_heightmap(
    seed: int,
    width: int = 512,
    height: int = 512,
    roughness: float = 0.5,
    octaves: int = 6,
    lacunarity: float = 2.0,
    base_scale: float = 4.0,
) -> np.ndarray:
    """Generate a 2D heightmap using layered noise (fBm).

    Args:
        seed: Deterministic seed.
        width, height: Output dimensions.
        roughness: Controls how much fine detail appears (persistence/gain).
        octaves: Number of noise layers.
        lacunarity: Frequency multiplier per octave.
        base_scale: Initial frequency scale.

    Returns:
        float32 array of shape (height, width), values in [0, 1].
    """
    y_coords, x_coords = np.mgrid[0:height, 0:width].astype(np.float32)

    result = np.zeros((height, width), dtype=np.float32)
    amplitude = 1.0
    frequency = base_scale / width
    gain = 0.3 + roughness * 0.5  # roughness maps to 0.3–0.8 persistence

    for i in range(octaves):
        octave_seed = seed + i * 31
        noise = _simplex_octave(
            x_coords * frequency * width,
            y_coords * frequency * height,
            octave_seed,
        )
        result += noise * amplitude
        amplitude *= gain
        frequency *= lacunarity

    # Normalize to [0, 1]
    rmin, rmax = result.min(), result.max()
    if rmax - rmin > 0:
        result = (result - rmin) / (rmax - rmin)
    else:
        result = np.full_like(result, 0.5)

    return result
```

**Step 4: Run tests**

Run: `pytest tests/terrain/test_heightmap.py -v`
Expected: 5 passed.

**Step 5: Commit**

```bash
git add src/planetgen/terrain/ tests/terrain/
git commit -m "feat: add noise-based heightmap generation with fBm octaves"
```

---

### Task 2.2: Biome Assignment (Whittaker Lookup)

**Files:**
- Create: `src/planetgen/biomes/whittaker.py`
- Test: `tests/biomes/test_whittaker.py`

**Step 1: Write the failing tests**

`tests/biomes/__init__.py` — empty.

`tests/biomes/test_whittaker.py`:
```python
import numpy as np
from planetgen.biomes.whittaker import assign_biomes, generate_climate_maps


def test_generate_climate_maps_shapes():
    temp, precip = generate_climate_maps(
        seed=42, width=128, height=128, water_level=0.3
    )
    assert temp.shape == (128, 128)
    assert precip.shape == (128, 128)


def test_generate_climate_maps_ranges():
    temp, precip = generate_climate_maps(
        seed=42, width=128, height=128, water_level=0.3
    )
    assert temp.min() >= -30.0
    assert temp.max() <= 50.0
    assert precip.min() >= 0.0


def test_assign_biomes_returns_id_map():
    temp = np.random.uniform(-10, 40, (64, 64)).astype(np.float32)
    precip = np.random.uniform(0, 3000, (64, 64)).astype(np.float32)
    biome_map = assign_biomes(temp, precip)
    assert biome_map.shape == (64, 64)
    assert biome_map.dtype == np.int32
    assert biome_map.min() >= 0


def test_assign_biomes_cold_dry_gives_tundra():
    temp = np.full((4, 4), -15.0, dtype=np.float32)
    precip = np.full((4, 4), 100.0, dtype=np.float32)
    biome_map = assign_biomes(temp, precip)
    # All cells should be the same biome (tundra region)
    assert np.all(biome_map == biome_map[0, 0])


def test_assign_biomes_deterministic():
    temp = np.random.uniform(-10, 40, (32, 32)).astype(np.float32)
    precip = np.random.uniform(0, 3000, (32, 32)).astype(np.float32)
    b1 = assign_biomes(temp, precip)
    b2 = assign_biomes(temp, precip)
    np.testing.assert_array_equal(b1, b2)
```

**Step 2: Run to verify failure**

Run: `pytest tests/biomes/test_whittaker.py -v`
Expected: FAIL

**Step 3: Write implementation**

`src/planetgen/biomes/whittaker.py`:
```python
from __future__ import annotations

import numpy as np

from planetgen.terrain.heightmap import generate_heightmap

# Whittaker biome lookup table
# Each entry: (temp_min, temp_max, precip_min, precip_max, biome_id, biome_name)
WHITTAKER_TABLE = [
    (-30, -5, 0, 500, 0, "arctic_tundra"),
    (-30, -5, 500, 5000, 1, "arctic_ice"),
    (-5, 5, 0, 500, 2, "cold_desert"),
    (-5, 5, 500, 1500, 3, "taiga"),
    (-5, 5, 1500, 5000, 4, "snow_forest"),
    (5, 15, 0, 500, 5, "temperate_grassland"),
    (5, 15, 500, 1500, 6, "temperate_forest"),
    (5, 15, 1500, 3000, 7, "temperate_rainforest"),
    (5, 15, 3000, 5000, 8, "wetlands"),
    (15, 25, 0, 500, 9, "arid_desert"),
    (15, 25, 500, 1500, 10, "savanna"),
    (15, 25, 1500, 3000, 11, "tropical_forest"),
    (15, 25, 3000, 5000, 12, "tropical_rainforest"),
    (25, 50, 0, 500, 13, "hot_desert"),
    (25, 50, 500, 1500, 14, "tropical_savanna"),
    (25, 50, 1500, 3000, 15, "tropical_jungle"),
    (25, 50, 3000, 5000, 16, "tropical_swamp"),
]

BIOME_NAMES = {entry[4]: entry[5] for entry in WHITTAKER_TABLE}


def generate_climate_maps(
    seed: int,
    width: int,
    height: int,
    water_level: float = 0.3,
) -> tuple[np.ndarray, np.ndarray]:
    """Generate temperature and precipitation maps.

    Temperature driven by latitude (y-axis) + elevation.
    Precipitation driven by separate noise layer.
    """
    # Temperature: warmest at equator (y=height/2), coldest at poles
    y_coords = np.arange(height, dtype=np.float32)
    latitude_factor = np.abs(y_coords - height / 2) / (height / 2)  # 0=equator, 1=pole
    base_temp = 40.0 - latitude_factor * 60.0  # +40 at equator, -20 at poles
    temperature = np.broadcast_to(base_temp[:, None], (height, width)).copy()

    # Add elevation cooling
    elevation_noise = generate_heightmap(seed=seed + 1000, width=width, height=height, roughness=0.4)
    temperature -= elevation_noise * 20.0  # Mountains are colder

    # Add local variation
    temp_noise = generate_heightmap(seed=seed + 2000, width=width, height=height, roughness=0.3)
    temperature += (temp_noise - 0.5) * 10.0

    temperature = temperature.astype(np.float32)

    # Precipitation: noise-based with orographic effect
    precip_base = generate_heightmap(seed=seed + 3000, width=width, height=height, roughness=0.5)
    precipitation = precip_base * 4000.0  # 0–4000mm range
    precipitation = precipitation.astype(np.float32)

    return temperature, precipitation


def assign_biomes(
    temperature: np.ndarray,
    precipitation: np.ndarray,
) -> np.ndarray:
    """Assign biome IDs using Whittaker diagram lookup."""
    h, w = temperature.shape
    biome_map = np.full((h, w), -1, dtype=np.int32)

    for t_min, t_max, p_min, p_max, biome_id, _ in WHITTAKER_TABLE:
        mask = (
            (temperature >= t_min) & (temperature < t_max) &
            (precipitation >= p_min) & (precipitation < p_max) &
            (biome_map == -1)  # only assign unassigned cells
        )
        biome_map[mask] = biome_id

    # Fallback: assign closest match for any remaining -1 cells
    unassigned = biome_map == -1
    if np.any(unassigned):
        # Default to temperate grassland
        biome_map[unassigned] = 5

    return biome_map
```

**Step 4: Run tests**

Run: `pytest tests/biomes/test_whittaker.py -v`
Expected: 5 passed.

**Step 5: Commit**

```bash
git add src/planetgen/biomes/ tests/biomes/
git commit -m "feat: add Whittaker biome assignment with climate map generation"
```

---

### Task 2.3: Terrain Map Export (PNG)

**Files:**
- Create: `src/planetgen/terrain/export.py`
- Test: `tests/terrain/test_export.py`

**Step 1: Write the failing tests**

`tests/terrain/test_export.py`:
```python
from pathlib import Path
import numpy as np
from PIL import Image
from planetgen.terrain.export import save_heightmap, save_biome_map


def test_save_heightmap_creates_16bit_png(tmp_path):
    hmap = np.random.rand(128, 128).astype(np.float32)
    out = tmp_path / "heightmap.png"
    save_heightmap(hmap, out)
    assert out.exists()
    img = Image.open(out)
    assert img.mode == "I;16"
    assert img.size == (128, 128)


def test_save_biome_map_creates_indexed_png(tmp_path):
    bmap = np.random.randint(0, 17, (64, 64), dtype=np.int32)
    out = tmp_path / "biome_map.png"
    save_biome_map(bmap, out)
    assert out.exists()
    img = Image.open(out)
    assert img.size == (64, 64)
```

**Step 2: Run to verify failure, then implement**

`src/planetgen/terrain/export.py`:
```python
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


def save_heightmap(heightmap: np.ndarray, path: Path) -> None:
    """Save heightmap as 16-bit grayscale PNG (Unreal Landscape format)."""
    # Scale [0,1] float to [0, 65535] uint16
    data_16 = (np.clip(heightmap, 0.0, 1.0) * 65535).astype(np.uint16)
    img = Image.fromarray(data_16, mode="I;16")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def save_biome_map(biome_map: np.ndarray, path: Path) -> None:
    """Save biome ID map as 8-bit indexed PNG."""
    data_8 = np.clip(biome_map, 0, 255).astype(np.uint8)
    img = Image.fromarray(data_8, mode="L")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
```

**Step 3: Run tests**

Run: `pytest tests/terrain/test_export.py -v`
Expected: 2 passed.

**Step 4: Commit**

```bash
git add src/planetgen/terrain/export.py tests/terrain/test_export.py
git commit -m "feat: add terrain map export (16-bit heightmap, biome map PNG)"
```

---

## Phase 3: Mineral/Rock Pipeline (Proof of Full Pipeline)

This is the critical phase — proves the entire pipeline end-to-end with the simplest asset category.

### Task 3.1: Asset Naming and Metadata

**Files:**
- Create: `src/planetgen/storage/naming.py`
- Create: `src/planetgen/storage/metadata.py`
- Test: `tests/storage/test_naming.py`
- Test: `tests/storage/test_metadata.py`

**Step 1: Write tests**

`tests/storage/__init__.py` — empty.

`tests/storage/test_naming.py`:
```python
from planetgen.storage.naming import asset_name, texture_name, validate_name


def test_asset_name():
    name = asset_name("volcanic_badlands", "mineral", "Obsidian_Cluster", "A")
    assert name == "SM_VolcanicBadlands_Mineral_ObsidianCluster_A"


def test_texture_name():
    name = texture_name("VolcanicBadlands_Mineral_ObsidianCluster_A", "Albedo", 1024)
    assert name == "T_VolcanicBadlands_Mineral_ObsidianCluster_A_Albedo_1K"


def test_validate_name_valid():
    assert validate_name("SM_VolcanicBadlands_Mineral_ObsidianCluster_A") is True


def test_validate_name_invalid():
    assert validate_name("obsidian rock thing") is False
```

`tests/storage/test_metadata.py`:
```python
import json
from planetgen.storage.metadata import AssetMetadata


def test_asset_metadata_creation():
    meta = AssetMetadata(
        asset_id="SM_VolcBad_Mineral_Obsidian_A",
        planet_seed=42,
        biome="volcanic_badlands",
        category="mineral",
        poly_count_lod0=1500,
        texture_res=1024,
        generation_method="tripo_v3",
        generation_prompt="Jagged obsidian formation",
    )
    assert meta.asset_id == "SM_VolcBad_Mineral_Obsidian_A"


def test_asset_metadata_to_json():
    meta = AssetMetadata(
        asset_id="SM_Test_Mineral_Rock_A",
        planet_seed=42,
        biome="test",
        category="mineral",
    )
    j = meta.model_dump_json()
    parsed = json.loads(j)
    assert parsed["category"] == "mineral"
    assert parsed["approved_by"] is None
```

**Step 2: Implement**

`src/planetgen/storage/naming.py`:
```python
from __future__ import annotations

import re


def _pascal_case(s: str) -> str:
    """Convert snake_case or space-separated to PascalCase."""
    return "".join(word.capitalize() for word in re.split(r"[_\s]+", s))


def asset_name(biome: str, category: str, name: str, variant: str = "A") -> str:
    """Generate Unreal-style asset name: SM_[Biome]_[Category]_[Name]_[Variant]."""
    return f"SM_{_pascal_case(biome)}_{_pascal_case(category)}_{_pascal_case(name)}_{variant}"


def texture_name(base_name: str, map_type: str, resolution: int) -> str:
    """Generate texture name: T_[BaseName]_[MapType]_[Res]."""
    res_label = f"{resolution // 1024}K" if resolution >= 1024 else str(resolution)
    return f"T_{base_name}_{map_type}_{res_label}"


_VALID_PATTERN = re.compile(r"^SM_[A-Z][A-Za-z0-9]+(_[A-Z][A-Za-z0-9]+){2,}$")


def validate_name(name: str) -> bool:
    """Check if asset name matches convention."""
    return bool(_VALID_PATTERN.match(name))
```

`src/planetgen/storage/metadata.py`:
```python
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
```

**Step 3: Run tests**

Run: `pytest tests/storage/ -v`
Expected: 6 passed.

**Step 4: Commit**

```bash
git add src/planetgen/storage/ tests/storage/
git commit -m "feat: add asset naming conventions and metadata model"
```

---

### Task 3.2: Generation Backend Interface

**Files:**
- Create: `src/planetgen/generation/backends/base.py`
- Create: `src/planetgen/generation/backends/tripo.py`
- Create: `src/planetgen/generation/router.py`
- Test: `tests/generation/test_router.py`

**Step 1: Write tests**

`tests/generation/__init__.py` — empty.

`tests/generation/test_router.py`:
```python
import pytest
from unittest.mock import AsyncMock, patch
from planetgen.generation.router import GenerationRouter, GenerationRequest, GenerationResult


def test_generation_request_creation():
    req = GenerationRequest(
        prompt="Jagged obsidian formation with glowing orange veins",
        asset_category="mineral",
        target_poly_count=2000,
        output_format="fbx",
    )
    assert req.asset_category == "mineral"
    assert req.target_poly_count == 2000


@pytest.mark.asyncio
async def test_router_selects_backend_from_config():
    router = GenerationRouter()
    req = GenerationRequest(
        prompt="test rock",
        asset_category="mineral",
    )
    backend_name = router.select_backend(req)
    assert backend_name in ("local", "cloud")


@pytest.mark.asyncio
async def test_router_generate_returns_result():
    mock_backend = AsyncMock()
    mock_backend.generate.return_value = GenerationResult(
        mesh_path="/tmp/test.fbx",
        texture_paths=["/tmp/test_albedo.png"],
        poly_count=1500,
        success=True,
    )

    router = GenerationRouter()
    router._backends["cloud"] = mock_backend

    req = GenerationRequest(prompt="test rock", asset_category="mineral")
    result = await router.generate(req, backend_override="cloud")
    assert result.success is True
    assert result.poly_count == 1500
```

**Step 2: Implement**

`src/planetgen/generation/backends/base.py`:
```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class GenerationRequest:
    prompt: str
    asset_category: str
    target_poly_count: int = 2000
    output_format: str = "fbx"
    concept_image_path: str | None = None
    style_preset: str | None = None


@dataclass
class GenerationResult:
    mesh_path: str = ""
    texture_paths: list[str] = field(default_factory=list)
    poly_count: int = 0
    success: bool = False
    error: str = ""


class GenerationBackend(ABC):
    @abstractmethod
    async def generate(self, request: GenerationRequest) -> GenerationResult:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        ...
```

`src/planetgen/generation/backends/tripo.py`:
```python
from __future__ import annotations

import os
import httpx

from .base import GenerationBackend, GenerationRequest, GenerationResult


class TripoBackend(GenerationBackend):
    def __init__(self, api_url: str = "https://api.tripo3d.ai/v2"):
        self.api_url = api_url
        self.api_key = os.environ.get("TRIPO_API_KEY", "")

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "type": "text_to_model",
            "prompt": request.prompt,
            "model_version": "v3.0-ultra",
            "face_limit": request.target_poly_count,
        }

        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{self.api_url}/task", json=payload, headers=headers
            )
            if resp.status_code != 200:
                return GenerationResult(success=False, error=resp.text)

            task_data = resp.json()
            task_id = task_data.get("data", {}).get("task_id", "")

            # Poll for completion
            for _ in range(60):
                import asyncio
                await asyncio.sleep(2)
                status_resp = await client.get(
                    f"{self.api_url}/task/{task_id}", headers=headers
                )
                status = status_resp.json().get("data", {}).get("status", "")
                if status == "success":
                    output = status_resp.json()["data"]["output"]
                    return GenerationResult(
                        mesh_path=output.get("model", ""),
                        texture_paths=[output.get("rendered_image", "")],
                        poly_count=request.target_poly_count,
                        success=True,
                    )
                elif status == "failed":
                    return GenerationResult(success=False, error="Task failed")

        return GenerationResult(success=False, error="Timeout")

    async def health_check(self) -> bool:
        return bool(self.api_key)
```

`src/planetgen/generation/router.py`:
```python
from __future__ import annotations

from planetgen.config import load_config
from planetgen.generation.backends.base import (
    GenerationBackend, GenerationRequest, GenerationResult,
)


# Re-export for convenience
GenerationRequest = GenerationRequest
GenerationResult = GenerationResult


class GenerationRouter:
    def __init__(self):
        self._config = load_config()
        self._backends: dict[str, GenerationBackend] = {}

    def register_backend(self, name: str, backend: GenerationBackend) -> None:
        self._backends[name] = backend

    def select_backend(self, request: GenerationRequest) -> str:
        routing = self._config.routing
        category_map = {
            "mineral": routing.minerals,
            "flora_simple": routing.flora_simple,
            "flora_complex": routing.flora_complex,
            "fauna": routing.fauna,
            "structure": routing.structures,
            "texture": routing.textures,
        }
        return category_map.get(request.asset_category, routing.fallback)

    async def generate(
        self,
        request: GenerationRequest,
        backend_override: str | None = None,
    ) -> GenerationResult:
        backend_name = backend_override or self.select_backend(request)
        backend = self._backends.get(backend_name)
        if not backend:
            return GenerationResult(
                success=False,
                error=f"No backend registered for '{backend_name}'",
            )
        return await backend.generate(request)
```

**Step 3: Run tests**

Run: `pytest tests/generation/ -v`
Expected: 3 passed.

**Step 4: Commit**

```bash
git add src/planetgen/generation/ tests/generation/
git commit -m "feat: add generation backend interface with Tripo adapter and routing"
```

---

### Task 3.3: Validation Pipeline

**Files:**
- Create: `src/planetgen/validation/checks.py`
- Test: `tests/validation/test_checks.py`

**Step 1: Write tests**

`tests/validation/__init__.py` — empty.

`tests/validation/test_checks.py`:
```python
import pytest
from planetgen.validation.checks import (
    ValidationResult,
    check_poly_count,
    check_bounding_box,
    check_naming_convention,
    check_textures_present,
    run_all_checks,
)


def test_check_poly_count_pass():
    result = check_poly_count(1500, budget=2000)
    assert result.passed is True


def test_check_poly_count_fail():
    result = check_poly_count(3000, budget=2000)
    assert result.passed is False
    assert "poly" in result.message.lower()


def test_check_bounding_box_pass():
    result = check_bounding_box(
        dimensions=(1.5, 1.0, 2.0),
        max_bounds=(3.0, 3.0, 3.0),
    )
    assert result.passed is True


def test_check_bounding_box_fail():
    result = check_bounding_box(
        dimensions=(5.0, 1.0, 2.0),
        max_bounds=(3.0, 3.0, 3.0),
    )
    assert result.passed is False


def test_check_naming_convention():
    assert check_naming_convention("SM_VolcanicBadlands_Mineral_Obsidian_A").passed is True
    assert check_naming_convention("bad name").passed is False


def test_check_textures_present():
    result = check_textures_present(
        present=["albedo", "normal", "roughness"],
        required=["albedo", "normal", "roughness"],
    )
    assert result.passed is True


def test_check_textures_missing():
    result = check_textures_present(
        present=["albedo"],
        required=["albedo", "normal", "roughness"],
    )
    assert result.passed is False
    assert "normal" in result.message.lower() or "roughness" in result.message.lower()


def test_run_all_checks():
    results = run_all_checks(
        poly_count=1500,
        poly_budget=2000,
        dimensions=(1.0, 1.0, 1.5),
        max_bounds=(3.0, 3.0, 3.0),
        asset_name="SM_Test_Mineral_Rock_A",
        textures_present=["albedo", "normal", "roughness"],
        textures_required=["albedo", "normal", "roughness"],
    )
    assert all(r.passed for r in results)


def test_run_all_checks_with_failures():
    results = run_all_checks(
        poly_count=5000,
        poly_budget=2000,
        dimensions=(5.0, 5.0, 5.0),
        max_bounds=(3.0, 3.0, 3.0),
        asset_name="bad name",
        textures_present=["albedo"],
        textures_required=["albedo", "normal", "roughness"],
    )
    failures = [r for r in results if not r.passed]
    assert len(failures) >= 3
```

**Step 2: Implement**

`src/planetgen/validation/checks.py`:
```python
from __future__ import annotations

from dataclasses import dataclass

from planetgen.storage.naming import validate_name


@dataclass
class ValidationResult:
    check_name: str
    passed: bool
    message: str = ""


def check_poly_count(count: int, budget: int) -> ValidationResult:
    passed = count <= budget
    msg = "" if passed else f"Poly count {count} exceeds budget {budget}"
    return ValidationResult("poly_count", passed, msg)


def check_bounding_box(
    dimensions: tuple[float, float, float],
    max_bounds: tuple[float, float, float],
) -> ValidationResult:
    passed = all(d <= m for d, m in zip(dimensions, max_bounds))
    msg = ""
    if not passed:
        msg = f"Dimensions {dimensions} exceed max bounds {max_bounds}"
    return ValidationResult("bounding_box", passed, msg)


def check_naming_convention(name: str) -> ValidationResult:
    passed = validate_name(name)
    msg = "" if passed else f"Name '{name}' does not match SM_[Pascal]_[Pascal]_... convention"
    return ValidationResult("naming", passed, msg)


def check_textures_present(
    present: list[str],
    required: list[str],
) -> ValidationResult:
    missing = [r for r in required if r not in present]
    passed = len(missing) == 0
    msg = "" if passed else f"Missing texture maps: {', '.join(missing)}"
    return ValidationResult("textures", passed, msg)


def run_all_checks(
    poly_count: int,
    poly_budget: int,
    dimensions: tuple[float, float, float],
    max_bounds: tuple[float, float, float],
    asset_name: str,
    textures_present: list[str],
    textures_required: list[str],
) -> list[ValidationResult]:
    return [
        check_poly_count(poly_count, poly_budget),
        check_bounding_box(dimensions, max_bounds),
        check_naming_convention(asset_name),
        check_textures_present(textures_present, textures_required),
    ]
```

**Step 3: Run tests**

Run: `pytest tests/validation/ -v`
Expected: 9 passed.

**Step 4: Commit**

```bash
git add src/planetgen/validation/ tests/validation/
git commit -m "feat: add asset validation pipeline with geometry, naming, texture checks"
```

---

### Task 3.4: Planet Storage Manager

**Files:**
- Create: `src/planetgen/storage/planet_store.py`
- Test: `tests/storage/test_planet_store.py`

**Step 1: Write tests**

`tests/storage/test_planet_store.py`:
```python
import json
from planetgen.storage.planet_store import PlanetStore
from planetgen.spec.schema import PlanetSpec, BiomeSpec


def test_create_planet_directory(tmp_path):
    store = PlanetStore(base_dir=tmp_path)
    spec = PlanetSpec(
        seed=42, planet_class="test",
        biomes=[BiomeSpec(type="test_biome", coverage=1.0, elevation="low")],
    )
    planet_dir = store.create_planet(spec)
    assert (planet_dir / "spec.json").exists()
    assert (planet_dir / "terrain").is_dir()
    assert (planet_dir / "assets" / "minerals").is_dir()
    assert (planet_dir / "previews").is_dir()


def test_save_and_load_spec(tmp_path):
    store = PlanetStore(base_dir=tmp_path)
    spec = PlanetSpec(
        seed=42, planet_class="volcanic",
        biomes=[BiomeSpec(type="lava", coverage=1.0, elevation="high")],
    )
    store.create_planet(spec)
    loaded = store.load_spec(42)
    assert loaded.seed == 42
    assert loaded.planet_class == "volcanic"


def test_list_planets(tmp_path):
    store = PlanetStore(base_dir=tmp_path)
    for seed in [10, 20, 30]:
        spec = PlanetSpec(
            seed=seed, planet_class="test",
            biomes=[BiomeSpec(type="t", coverage=1.0, elevation="low")],
        )
        store.create_planet(spec)
    planets = store.list_planets()
    assert set(planets) == {10, 20, 30}
```

**Step 2: Implement**

`src/planetgen/storage/planet_store.py`:
```python
from __future__ import annotations

import json
from pathlib import Path

from planetgen.spec.schema import PlanetSpec


class PlanetStore:
    def __init__(self, base_dir: Path | str = "./planets"):
        self.base_dir = Path(base_dir)

    def _planet_dir(self, seed: int) -> Path:
        return self.base_dir / str(seed)

    def create_planet(self, spec: PlanetSpec) -> Path:
        planet_dir = self._planet_dir(spec.seed)
        subdirs = [
            "terrain", "terrain/placement_maps",
            "assets/flora", "assets/fauna", "assets/minerals",
            "assets/structures", "assets/scatter",
            "materials/terrain",
            "previews/biome_previews", "previews/asset_thumbnails",
            "unreal_import",
        ]
        for sub in subdirs:
            (planet_dir / sub).mkdir(parents=True, exist_ok=True)

        spec_path = planet_dir / "spec.json"
        spec_path.write_text(spec.model_dump_json(indent=2))
        return planet_dir

    def load_spec(self, seed: int) -> PlanetSpec:
        spec_path = self._planet_dir(seed) / "spec.json"
        return PlanetSpec.model_validate_json(spec_path.read_text())

    def list_planets(self) -> list[int]:
        if not self.base_dir.exists():
            return []
        seeds = []
        for p in self.base_dir.iterdir():
            if p.is_dir() and (p / "spec.json").exists():
                try:
                    seeds.append(int(p.name))
                except ValueError:
                    pass
        return sorted(seeds)
```

**Step 3: Run tests**

Run: `pytest tests/storage/test_planet_store.py -v`
Expected: 3 passed.

**Step 4: Commit**

```bash
git add src/planetgen/storage/planet_store.py tests/storage/test_planet_store.py
git commit -m "feat: add planet storage manager with directory structure and spec persistence"
```

---

### Task 3.5: Mineral Generation Orchestrator (End-to-End)

**Files:**
- Create: `src/planetgen/generation/minerals.py`
- Test: `tests/generation/test_minerals.py`

This is the integration task that ties spec → LLM prompt → 3D backend → validation → storage.

**Step 1: Write tests**

`tests/generation/test_minerals.py`:
```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from planetgen.generation.minerals import MineralGenerator, MineralTask
from planetgen.spec.schema import PlanetSpec, BiomeSpec
from planetgen.generation.backends.base import GenerationResult


@pytest.fixture
def sample_spec():
    return PlanetSpec(
        seed=42,
        planet_class="volcanic",
        biomes=[
            BiomeSpec(type="lava_fields", coverage=0.6, elevation="high"),
            BiomeSpec(type="obsidian_flats", coverage=0.4, elevation="low"),
        ],
        mineral_profile=["sulfur", "obsidian", "volcanic_glass"],
    )


def test_decompose_mineral_tasks(sample_spec):
    gen = MineralGenerator()
    tasks = gen.decompose(sample_spec)
    assert len(tasks) > 0
    assert all(isinstance(t, MineralTask) for t in tasks)
    # Should have tasks for each mineral in each biome
    assert any(t.mineral_type == "obsidian" for t in tasks)


def test_mineral_task_builds_prompt():
    task = MineralTask(
        biome="volcanic_badlands",
        mineral_type="obsidian",
        variant="A",
        planet_seed=42,
    )
    prompt = task.build_prompt()
    assert "obsidian" in prompt.lower()
    assert "volcanic" in prompt.lower()


@pytest.mark.asyncio
async def test_generate_single_mineral():
    gen = MineralGenerator()
    task = MineralTask(
        biome="volcanic_badlands",
        mineral_type="obsidian",
        variant="A",
        planet_seed=42,
    )

    mock_router = AsyncMock()
    mock_router.generate.return_value = GenerationResult(
        mesh_path="/tmp/obsidian.fbx",
        texture_paths=["/tmp/obsidian_albedo.png"],
        poly_count=1500,
        success=True,
    )

    result = await gen.generate_one(task, router=mock_router)
    assert result.success is True
    mock_router.generate.assert_called_once()
```

**Step 2: Implement**

`src/planetgen/generation/minerals.py`:
```python
from __future__ import annotations

from dataclasses import dataclass, field

from planetgen.spec.schema import PlanetSpec
from planetgen.generation.backends.base import GenerationRequest, GenerationResult
from planetgen.storage.naming import asset_name


@dataclass
class MineralTask:
    biome: str
    mineral_type: str
    variant: str = "A"
    planet_seed: int = 0

    def build_prompt(self) -> str:
        return (
            f"Game-ready 3D {self.mineral_type} mineral formation, "
            f"found in {self.biome.replace('_', ' ')} biome. "
            f"Stylized, suitable for isometric top-down game. "
            f"Sharp detail, interesting silhouette, roughly 1-2 meters tall. "
            f"Single isolated rock/mineral cluster on flat base."
        )

    @property
    def asset_id(self) -> str:
        return asset_name(self.biome, "Mineral", self.mineral_type, self.variant)


class MineralGenerator:
    def decompose(self, spec: PlanetSpec) -> list[MineralTask]:
        """Break a planet spec into individual mineral generation tasks."""
        tasks = []
        variants = ["A", "B", "C"]

        for biome in spec.biomes:
            for mineral in spec.mineral_profile:
                # Generate 2-3 variants per mineral per biome
                num_variants = min(3, max(2, int(biome.coverage * 5)))
                for i in range(num_variants):
                    tasks.append(MineralTask(
                        biome=biome.type,
                        mineral_type=mineral,
                        variant=variants[i % len(variants)],
                        planet_seed=spec.seed,
                    ))

        return tasks

    async def generate_one(
        self,
        task: MineralTask,
        router,
    ) -> GenerationResult:
        """Generate a single mineral asset."""
        request = GenerationRequest(
            prompt=task.build_prompt(),
            asset_category="mineral",
            target_poly_count=2000,
            output_format="fbx",
        )
        return await router.generate(request)
```

**Step 3: Run tests**

Run: `pytest tests/generation/test_minerals.py -v`
Expected: 3 passed.

**Step 4: Commit**

```bash
git add src/planetgen/generation/minerals.py tests/generation/test_minerals.py
git commit -m "feat: add mineral generation orchestrator with task decomposition"
```

---

## Phase 4-9: Remaining Phases (Summary)

Phases 4-9 follow the same TDD pattern established above. Each phase adds one layer of the pipeline.

### Phase 4: Texture Generation Pipeline

- **Task 4.1:** ComfyUI workflow client (HTTP API wrapper for submitting workflows)
- **Task 4.2:** Tiling texture generation workflow (FLUX + tiling mode)
- **Task 4.3:** CHORD PBR extraction workflow (albedo → full svBRDF)
- **Task 4.4:** Palette enforcement post-processor (HSV histogram check + snap)
- **Task 4.5:** Texture export and naming

### Phase 5: Flora Generation

- **Task 5.1:** L-system grammar engine (stochastic rules, Blender mesh output)
- **Task 5.2:** Flora concept art generator (FLUX + ControlNet Depth)
- **Task 5.3:** Complex flora 3D generation (concept → TRELLIS.2)
- **Task 5.4:** Flora post-processing pipeline (retopo, LOD, collision, PBR)
- **Task 5.5:** Flora decomposer (planet spec → flora tasks per biome)

### Phase 6: Structure Generation

- **Task 6.1:** Structure concept art generator (isometric 3/4 view)
- **Task 6.2:** Structure 3D generation (concept → Tripo/TRELLIS)
- **Task 6.3:** Grid snap post-processor (align bounding box to 2m grid)
- **Task 6.4:** Structure decomposer

### Phase 7: Fauna Generation

- **Task 7.1:** Creature brief generator (LLM → structured creature descriptions)
- **Task 7.2:** Multi-view concept art generator (front + side + 3/4)
- **Task 7.3:** CLIP scoring selector (pick best concept from candidates)
- **Task 7.4:** Fauna 3D generation (Tripo primary, TRELLIS fallback)
- **Task 7.5:** Fauna post-processing (higher poly budget, LOD0-2, capsule collision)
- **Task 7.6:** Fauna decomposer with ecological rules

### Phase 8: Orchestration

- **Task 8.1:** Celery task definitions (one per generation type)
- **Task 8.2:** Redis broker setup and config
- **Task 8.3:** Planet job manager (spec → decompose → enqueue → collect → validate → package)
- **Task 8.4:** Priority lanes (HIGH/NORMAL/LOW)
- **Task 8.5:** Retry logic with prompt adjustment
- **Task 8.6:** CLI interface (Typer) for factory and designer modes
- **Task 8.7:** FastAPI endpoints for designer mode

### Phase 9: Unreal Export Packaging

- **Task 9.1:** Manifest generator (JSON with all assets, metadata, placement rules)
- **Task 9.2:** Splatmap generator (biome map → material weight maps)
- **Task 9.3:** Data table CSV exporter (for UE Data Tables)
- **Task 9.4:** Import config generator (UE commandlet instructions)
- **Task 9.5:** Preview renderer (Blender isometric camera → planet overview + biome previews)
- **Task 9.6:** Full planet packaging (zip/folder with everything)

---

## Execution Notes

- **Start with Phase 0-3** — this proves the entire pipeline end-to-end with minerals
- **Each phase is independently testable** — run `pytest` after every task
- **Blender headless scripts** are tested via subprocess calls in integration tests (not unit tests)
- **Cloud API tests** use mocks for unit tests; add separate integration test suite gated behind `TRIPO_API_KEY` env var
- **ComfyUI workflows** are JSON files tested by submitting to a local ComfyUI instance (integration tests)

## Dependencies to Install Before Starting

```bash
pip install -e ".[dev,api,ai]"
# Also needed for later phases:
# - Blender 4.x with bpy (for headless mesh processing)
# - ComfyUI running locally (for texture generation)
# - Redis server (for Celery in Phase 8)
```
