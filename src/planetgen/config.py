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
