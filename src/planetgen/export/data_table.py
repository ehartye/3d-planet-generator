"""UE Data Table CSV exporter for asset and material metadata.

Produces CSV files that Unreal Engine 5 can import directly as Data Tables,
enabling automatic configuration of spawning rules, material assignments,
and LOD settings.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from planetgen.export.manifest import PlanetManifest

# ---------------------------------------------------------------------------
# Column definitions -- these become the CSV header row.
# ---------------------------------------------------------------------------

ASSET_TABLE_COLUMNS: list[str] = [
    "RowName",
    "AssetId",
    "Category",
    "Biome",
    "MeshPath",
    "PolyCountLOD0",
    "LODCount",
    "CollisionType",
    "NaniteEligible",
    "PlacementBiomes",
    "SpawnWeight",
    "MinScale",
    "MaxScale",
]

MATERIAL_TABLE_COLUMNS: list[str] = [
    "RowName",
    "MaterialId",
    "Biome",
    "AlbedoPath",
    "NormalPath",
    "RoughnessPath",
    "MetallicPath",
    "TilingScale",
]

# ---------------------------------------------------------------------------
# Row dataclasses
# ---------------------------------------------------------------------------


@dataclass
class AssetTableRow:
    """A single row in the UE asset Data Table."""

    row_name: str
    asset_id: str
    category: str
    biome: str
    mesh_path: str = ""
    poly_count_lod0: int = 0
    lod_count: int = 2
    collision_type: str = "convex_hull"
    nanite_eligible: bool = True
    placement_biomes: str = ""
    spawn_weight: float = 1.0
    min_scale: float = 0.8
    max_scale: float = 1.2

    def to_row(self) -> list[str]:
        """Return field values as strings in ASSET_TABLE_COLUMNS order."""
        return [
            self.row_name,
            self.asset_id,
            self.category,
            self.biome,
            self.mesh_path,
            str(self.poly_count_lod0),
            str(self.lod_count),
            self.collision_type,
            str(self.nanite_eligible).lower(),
            self.placement_biomes,
            str(self.spawn_weight),
            str(self.min_scale),
            str(self.max_scale),
        ]


@dataclass
class MaterialTableRow:
    """A single row in the UE material Data Table."""

    row_name: str
    material_id: str
    biome: str
    albedo_path: str = ""
    normal_path: str = ""
    roughness_path: str = ""
    metallic_path: str = ""
    tiling_scale: float = 1.0

    def to_row(self) -> list[str]:
        """Return field values as strings in MATERIAL_TABLE_COLUMNS order."""
        return [
            self.row_name,
            self.material_id,
            self.biome,
            self.albedo_path,
            self.normal_path,
            self.roughness_path,
            self.metallic_path,
            str(self.tiling_scale),
        ]


# ---------------------------------------------------------------------------
# CSV writers
# ---------------------------------------------------------------------------


def write_asset_table(rows: list[AssetTableRow], output_path: Path) -> Path:
    """Write asset rows as a CSV file with ASSET_TABLE_COLUMNS header.

    Returns the path written.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(ASSET_TABLE_COLUMNS)
        for row in rows:
            writer.writerow(row.to_row())
    return output_path


def write_material_table(rows: list[MaterialTableRow], output_path: Path) -> Path:
    """Write material rows as a CSV file with MATERIAL_TABLE_COLUMNS header.

    Returns the path written.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(MATERIAL_TABLE_COLUMNS)
        for row in rows:
            writer.writerow(row.to_row())
    return output_path


# ---------------------------------------------------------------------------
# Manifest conversion
# ---------------------------------------------------------------------------


def build_asset_rows_from_manifest(manifest: PlanetManifest) -> list[AssetTableRow]:
    """Convert a PlanetManifest's asset entries to AssetTableRow instances.

    Sets mesh_path to UE content path format:
        /Game/Planets/{seed}/{category}/{asset_id}

    Joins placement_biomes list with commas.
    """
    rows: list[AssetTableRow] = []
    for entry in manifest.assets:
        row = AssetTableRow(
            row_name=entry.asset_id,
            asset_id=entry.asset_id,
            category=entry.category,
            biome=entry.biome,
            mesh_path=f"/Game/Planets/{manifest.seed}/{entry.category}/{entry.asset_id}",
            poly_count_lod0=entry.poly_count_lod0,
            lod_count=entry.lod_count,
            collision_type=entry.collision_type,
            nanite_eligible=entry.nanite_eligible,
            placement_biomes=",".join(entry.placement_biomes),
            spawn_weight=1.0,
            min_scale=0.8,
            max_scale=1.2,
        )
        rows.append(row)
    return rows
