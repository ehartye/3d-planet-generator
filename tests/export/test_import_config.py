"""Tests for the UE import config generator."""

import json
from pathlib import Path

from planetgen.export.import_config import (
    FBXImportSettings,
    LandscapeImportSettings,
    AssetImportRule,
    ImportConfig,
    generate_import_config,
    write_import_config,
    load_import_config,
)
from planetgen.export.manifest import (
    PlanetManifest,
    ManifestAssetEntry,
    ManifestTerrainEntry,
)


def _make_test_manifest(
    *,
    nanite_eligible: bool = True,
    extra_assets: list[ManifestAssetEntry] | None = None,
) -> PlanetManifest:
    """Return a minimal manifest for testing."""
    assets = [
        ManifestAssetEntry(
            asset_id="SM_Vol_Mineral_Obs_A",
            category="mineral",
            biome="volcanic",
            mesh_path="assets/minerals/SM_Vol_Mineral_Obs_A.fbx",
            texture_paths=[],
            nanite_eligible=nanite_eligible,
            placement_biomes=["volcanic"],
        ),
    ]
    if extra_assets:
        assets.extend(extra_assets)

    return PlanetManifest(
        seed=42,
        planet_class="volcanic",
        biomes=["volcanic"],
        assets=assets,
        terrain=ManifestTerrainEntry(
            splatmap_paths=["terrain/splatmap_layer0.png"],
        ),
        materials=[],
    )


# ---------- Dataclass default tests ----------


def test_fbx_import_settings_defaults():
    s = FBXImportSettings()
    assert s.import_mesh is True
    assert s.import_materials is False
    assert s.import_textures is False
    assert s.auto_generate_collision is False
    assert s.combine_meshes is True
    assert s.nanite_enabled is True
    assert s.lod_detection == "suffix"


def test_landscape_settings_defaults():
    ls = LandscapeImportSettings()
    assert ls.heightmap_path == ""
    assert ls.scale_x == 100.0
    assert ls.scale_y == 100.0
    assert ls.scale_z == 100.0
    assert ls.section_size == 63
    assert ls.sections_per_component == 1
    assert ls.component_count_x == 8
    assert ls.component_count_y == 8


def test_asset_import_rule_defaults():
    rule = AssetImportRule(
        asset_id="SM_Test_A",
        source_path="assets/SM_Test_A.fbx",
        destination_path="/Game/Planets/42/flora/SM_Test_A",
    )
    assert isinstance(rule.fbx_settings, FBXImportSettings)
    assert rule.material_instance == ""
    assert rule.tags == []


# ---------- generate_import_config ----------


def test_generate_import_config_from_manifest():
    manifest = _make_test_manifest()
    config = generate_import_config(manifest)

    assert config.planet_seed == 42
    assert len(config.asset_rules) == len(manifest.assets)


def test_generate_import_config_destination_paths():
    manifest = _make_test_manifest()
    config = generate_import_config(manifest)

    rule = config.asset_rules[0]
    expected = "/Game/Planets/42/mineral/SM_Vol_Mineral_Obs_A"
    assert rule.destination_path == expected


def test_generate_import_config_landscape():
    manifest = _make_test_manifest()
    config = generate_import_config(manifest)

    assert config.landscape.heightmap_path == manifest.terrain.heightmap_path
    assert config.splatmap_paths == manifest.terrain.splatmap_paths


def test_generate_import_config_tags():
    manifest = _make_test_manifest()
    config = generate_import_config(manifest)

    rule = config.asset_rules[0]
    assert "mineral" in rule.tags
    assert "volcanic" in rule.tags


def test_import_config_nanite_from_manifest():
    manifest_nanite_off = _make_test_manifest(nanite_eligible=False)
    config = generate_import_config(manifest_nanite_off)

    rule = config.asset_rules[0]
    assert rule.fbx_settings.nanite_enabled is False

    manifest_nanite_on = _make_test_manifest(nanite_eligible=True)
    config_on = generate_import_config(manifest_nanite_on)

    rule_on = config_on.asset_rules[0]
    assert rule_on.fbx_settings.nanite_enabled is True


# ---------- write / load round-trip ----------


def test_write_and_load_import_config(tmp_path):
    manifest = _make_test_manifest()
    config = generate_import_config(manifest)

    out_file = tmp_path / "import_config.json"
    written = write_import_config(config, out_file)

    assert written == out_file
    assert out_file.exists()

    loaded = load_import_config(out_file)
    assert isinstance(loaded, dict)
    assert loaded["planet_seed"] == 42
    assert len(loaded["asset_rules"]) == 1
    assert loaded["landscape"]["heightmap_path"] == "terrain/heightmap_16bit.png"
