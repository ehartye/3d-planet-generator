"""UE Import Config generator for planet asset packages.

Produces a JSON configuration file that drives Unreal Engine 5's import
commandlet -- specifying how to import FBX meshes, assign material instances,
configure Nanite, and set up landscape from heightmap/splatmap data.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from planetgen.export.manifest import PlanetManifest


# ---------------------------------------------------------------------------
# FBX import settings
# ---------------------------------------------------------------------------


@dataclass
class FBXImportSettings:
    """Per-asset FBX import options for UE's import pipeline."""

    import_mesh: bool = True
    import_materials: bool = False  # we use UE Material Instances
    import_textures: bool = False  # textures imported separately
    auto_generate_collision: bool = False  # we provide UCX_ meshes
    combine_meshes: bool = True
    nanite_enabled: bool = True
    lod_detection: str = "suffix"  # detect LODs via _LOD0/_LOD1 suffix


# ---------------------------------------------------------------------------
# Landscape import settings
# ---------------------------------------------------------------------------


@dataclass
class LandscapeImportSettings:
    """Configuration for UE landscape import from heightmap data."""

    heightmap_path: str = ""
    scale_x: float = 100.0
    scale_y: float = 100.0
    scale_z: float = 100.0
    section_size: int = 63  # UE landscape section size
    sections_per_component: int = 1
    component_count_x: int = 8
    component_count_y: int = 8


# ---------------------------------------------------------------------------
# Asset import rule
# ---------------------------------------------------------------------------


@dataclass
class AssetImportRule:
    """Import instructions for a single asset."""

    asset_id: str
    source_path: str  # relative path in package
    destination_path: str  # UE content browser path
    fbx_settings: FBXImportSettings = field(default_factory=FBXImportSettings)
    material_instance: str = ""  # UE material instance to assign
    tags: list[str] = field(default_factory=list)  # UE asset tags


# ---------------------------------------------------------------------------
# Top-level import config
# ---------------------------------------------------------------------------


@dataclass
class ImportConfig:
    """Root configuration describing a full planet import into UE5."""

    planet_seed: int
    ue_project_path: str = "/Game/Planets"
    asset_rules: list[AssetImportRule] = field(default_factory=list)
    landscape: LandscapeImportSettings = field(
        default_factory=LandscapeImportSettings,
    )
    data_table_path: str = ""  # path to CSV data table
    splatmap_paths: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Generator
# ---------------------------------------------------------------------------


def generate_import_config(manifest: PlanetManifest) -> ImportConfig:
    """Create an ImportConfig from a PlanetManifest.

    For each asset in the manifest an :class:`AssetImportRule` is created with:

    * ``destination_path`` following the UE content browser convention
      ``/Game/Planets/{seed}/{category}/{asset_id}``
    * ``nanite_enabled`` driven by ``asset.nanite_eligible``
    * ``tags`` populated with ``[category, biome]``

    Landscape heightmap and splatmap paths are copied from the manifest's
    terrain entry, and the data table path is set to the conventional CSV
    location.
    """
    rules: list[AssetImportRule] = []
    for asset in manifest.assets:
        fbx = FBXImportSettings(nanite_enabled=asset.nanite_eligible)
        rule = AssetImportRule(
            asset_id=asset.asset_id,
            source_path=asset.mesh_path,
            destination_path=(
                f"/Game/Planets/{manifest.seed}"
                f"/{asset.category}/{asset.asset_id}"
            ),
            fbx_settings=fbx,
            tags=[asset.category, asset.biome],
        )
        rules.append(rule)

    landscape = LandscapeImportSettings(
        heightmap_path=manifest.terrain.heightmap_path,
    )

    return ImportConfig(
        planet_seed=manifest.seed,
        asset_rules=rules,
        landscape=landscape,
        data_table_path=f"data/asset_table_{manifest.seed}.csv",
        splatmap_paths=list(manifest.terrain.splatmap_paths),
    )


# ---------------------------------------------------------------------------
# I/O helpers
# ---------------------------------------------------------------------------


def write_import_config(config: ImportConfig, output_path: Path) -> Path:
    """Serialize *config* to pretty-printed JSON and write to *output_path*.

    Returns the path written.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(asdict(config), indent=2),
        encoding="utf-8",
    )
    return output_path


def load_import_config(path: Path) -> dict:
    """Read an import-config JSON file and return it as a plain dict.

    No deserialization to dataclasses is performed -- the caller can inspect
    or forward the raw dict to the UE import commandlet.
    """
    return json.loads(path.read_text(encoding="utf-8"))
