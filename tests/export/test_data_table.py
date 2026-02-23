"""Tests for the UE Data Table CSV exporter."""

import csv
from pathlib import Path

from planetgen.export.data_table import (
    ASSET_TABLE_COLUMNS,
    MATERIAL_TABLE_COLUMNS,
    AssetTableRow,
    MaterialTableRow,
    write_asset_table,
    write_material_table,
    build_asset_rows_from_manifest,
)
from planetgen.export.manifest import (
    PlanetManifest,
    ManifestAssetEntry,
    ManifestTerrainEntry,
)


# ---------- Column definitions ----------


def test_asset_table_columns_count():
    assert len(ASSET_TABLE_COLUMNS) == 13


def test_material_table_columns_count():
    assert len(MATERIAL_TABLE_COLUMNS) == 8


# ---------- AssetTableRow ----------


def test_asset_row_to_row_length():
    row = AssetTableRow(
        row_name="SM_Volcanic_Flora_Fern_A",
        asset_id="SM_Volcanic_Flora_Fern_A",
        category="flora",
        biome="volcanic_badlands",
    )
    assert len(row.to_row()) == len(ASSET_TABLE_COLUMNS)


def test_asset_row_to_row_values():
    row = AssetTableRow(
        row_name="SM_Volcanic_Flora_Fern_A",
        asset_id="SM_Volcanic_Flora_Fern_A",
        category="flora",
        biome="volcanic_badlands",
        mesh_path="/Game/Planets/42/Flora/SM_Volcanic_Flora_Fern_A",
        poly_count_lod0=1500,
        lod_count=3,
        collision_type="convex_hull",
        nanite_eligible=True,
        placement_biomes="volcanic_badlands,frozen_tundra",
        spawn_weight=0.7,
        min_scale=0.5,
        max_scale=1.5,
    )
    values = row.to_row()
    assert values[0] == "SM_Volcanic_Flora_Fern_A"  # RowName
    assert values[1] == "SM_Volcanic_Flora_Fern_A"  # AssetId
    assert values[2] == "flora"                      # Category
    assert values[3] == "volcanic_badlands"          # Biome
    assert values[4] == "/Game/Planets/42/Flora/SM_Volcanic_Flora_Fern_A"  # MeshPath
    assert values[5] == "1500"                       # PolyCountLOD0
    assert values[6] == "3"                          # LODCount
    assert values[7] == "convex_hull"                # CollisionType
    assert values[8] == "true"                       # NaniteEligible
    assert values[9] == "volcanic_badlands,frozen_tundra"  # PlacementBiomes
    assert values[10] == "0.7"                       # SpawnWeight
    assert values[11] == "0.5"                       # MinScale
    assert values[12] == "1.5"                       # MaxScale


# ---------- MaterialTableRow ----------


def test_material_row_to_row_values():
    row = MaterialTableRow(
        row_name="M_Volcanic_Ground",
        material_id="M_Volcanic_Ground",
        biome="volcanic_badlands",
        albedo_path="/Game/Planets/42/Materials/M_Volcanic_Ground_albedo",
        normal_path="/Game/Planets/42/Materials/M_Volcanic_Ground_normal",
        roughness_path="/Game/Planets/42/Materials/M_Volcanic_Ground_roughness",
        metallic_path="/Game/Planets/42/Materials/M_Volcanic_Ground_metallic",
        tiling_scale=2.0,
    )
    values = row.to_row()
    assert len(values) == len(MATERIAL_TABLE_COLUMNS)
    assert values[0] == "M_Volcanic_Ground"  # RowName
    assert values[1] == "M_Volcanic_Ground"  # MaterialId
    assert values[2] == "volcanic_badlands"  # Biome
    assert values[3] == "/Game/Planets/42/Materials/M_Volcanic_Ground_albedo"
    assert values[4] == "/Game/Planets/42/Materials/M_Volcanic_Ground_normal"
    assert values[5] == "/Game/Planets/42/Materials/M_Volcanic_Ground_roughness"
    assert values[6] == "/Game/Planets/42/Materials/M_Volcanic_Ground_metallic"
    assert values[7] == "2.0"  # TilingScale


# ---------- write_asset_table ----------


def test_write_asset_table_creates_file(tmp_path):
    rows = [
        AssetTableRow(
            row_name="SM_Test_A",
            asset_id="SM_Test_A",
            category="flora",
            biome="volcanic",
        ),
    ]
    out = tmp_path / "assets.csv"
    result = write_asset_table(rows, out)
    assert result == out
    assert out.exists()


def test_write_asset_table_header(tmp_path):
    rows = [
        AssetTableRow(
            row_name="SM_Test_A",
            asset_id="SM_Test_A",
            category="flora",
            biome="volcanic",
        ),
    ]
    out = tmp_path / "assets.csv"
    write_asset_table(rows, out)

    with open(out, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
    assert header == ASSET_TABLE_COLUMNS


def test_write_asset_table_row_count(tmp_path):
    rows = [
        AssetTableRow(
            row_name=f"SM_Test_{i}",
            asset_id=f"SM_Test_{i}",
            category="flora",
            biome="volcanic",
        )
        for i in range(3)
    ]
    out = tmp_path / "assets.csv"
    write_asset_table(rows, out)

    with open(out, newline="", encoding="utf-8") as f:
        all_lines = list(csv.reader(f))
    # 1 header + 3 data rows = 4 total
    assert len(all_lines) == 4


# ---------- write_material_table ----------


def test_write_material_table_creates_file(tmp_path):
    rows = [
        MaterialTableRow(
            row_name="M_Test_A",
            material_id="M_Test_A",
            biome="volcanic",
        ),
    ]
    out = tmp_path / "materials.csv"
    result = write_material_table(rows, out)
    assert result == out
    assert out.exists()


# ---------- build_asset_rows_from_manifest ----------


def test_build_asset_rows_from_manifest():
    manifest = PlanetManifest(
        seed=42,
        planet_class="volcanic",
        biomes=["volcanic"],
        assets=[
            ManifestAssetEntry(
                asset_id="SM_Volcanic_Mineral_Obsidian_A",
                category="mineral",
                biome="volcanic",
                mesh_path="assets/minerals/SM_Volcanic_Mineral_Obsidian_A.fbx",
                texture_paths=[],
                placement_biomes=["volcanic"],
            ),
            ManifestAssetEntry(
                asset_id="SM_Volcanic_Flora_Fern_A",
                category="flora",
                biome="volcanic",
                mesh_path="assets/flora/SM_Volcanic_Flora_Fern_A.fbx",
                texture_paths=[],
                placement_biomes=["volcanic"],
            ),
        ],
        terrain=ManifestTerrainEntry(),
        materials=[],
    )
    rows = build_asset_rows_from_manifest(manifest)
    assert len(rows) == 2

    # Verify first row has correct UE content path
    mineral_row = rows[0]
    assert mineral_row.asset_id == "SM_Volcanic_Mineral_Obsidian_A"
    assert mineral_row.category == "mineral"
    assert mineral_row.mesh_path == "/Game/Planets/42/mineral/SM_Volcanic_Mineral_Obsidian_A"
    assert mineral_row.placement_biomes == "volcanic"
    assert mineral_row.row_name == "SM_Volcanic_Mineral_Obsidian_A"

    # Verify second row
    flora_row = rows[1]
    assert flora_row.asset_id == "SM_Volcanic_Flora_Fern_A"
    assert flora_row.category == "flora"
    assert flora_row.mesh_path == "/Game/Planets/42/flora/SM_Volcanic_Flora_Fern_A"
    assert flora_row.placement_biomes == "volcanic"
