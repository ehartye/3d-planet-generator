import json
from pathlib import Path

from planetgen.spec.schema import PlanetSpec, BiomeSpec
from planetgen.export.manifest import (
    ManifestAssetEntry,
    ManifestTerrainEntry,
    ManifestMaterialEntry,
    PlanetManifest,
    ManifestGenerator,
)


def make_test_spec():
    return PlanetSpec(
        seed=42,
        planet_class="volcanic",
        biomes=[
            BiomeSpec(type="volcanic_badlands", coverage=0.6),
            BiomeSpec(type="frozen_tundra", coverage=0.4),
        ],
        mineral_profile=["obsidian"],
    )


def make_sample_asset_results():
    return [
        {
            "asset_id": "SM_VolcBad_Flora_LavaFern_A",
            "category": "flora",
            "biome": "volcanic_badlands",
            "mesh_path": "assets/flora/SM_VolcBad_Flora_LavaFern_A.fbx",
            "texture_paths": [
                "assets/flora/SM_VolcBad_Flora_LavaFern_A_albedo.png",
                "assets/flora/SM_VolcBad_Flora_LavaFern_A_normal.png",
            ],
            "poly_count": 1500,
        },
        {
            "asset_id": "SM_FrozTun_Fauna_IceBeetle_A",
            "category": "fauna",
            "biome": "frozen_tundra",
            "mesh_path": "assets/fauna/SM_FrozTun_Fauna_IceBeetle_A.fbx",
            "texture_paths": [
                "assets/fauna/SM_FrozTun_Fauna_IceBeetle_A_albedo.png",
            ],
            "poly_count": 3200,
            "collision_type": "capsule",
        },
    ]


def make_sample_material_entries():
    return [
        {
            "material_id": "M_VolcBad_Ground",
            "biome": "volcanic_badlands",
            "albedo_path": "materials/M_VolcBad_Ground_albedo.png",
            "normal_path": "materials/M_VolcBad_Ground_normal.png",
            "roughness_path": "materials/M_VolcBad_Ground_roughness.png",
            "additional_maps": {"emissive": "materials/M_VolcBad_Ground_emissive.png"},
        },
    ]


# ---------- Model default tests ----------


def test_manifest_asset_entry_defaults():
    entry = ManifestAssetEntry(
        asset_id="SM_Test_Flora_A",
        category="flora",
        biome="volcanic_badlands",
        mesh_path="assets/flora/SM_Test_Flora_A.fbx",
        texture_paths=["assets/flora/SM_Test_Flora_A_albedo.png"],
        placement_biomes=["volcanic_badlands"],
    )
    assert entry.lod_count == 2
    assert entry.poly_count_lod0 == 0
    assert entry.has_collision is True
    assert entry.collision_type == "convex_hull"
    assert entry.nanite_eligible is True


def test_manifest_terrain_entry_defaults():
    terrain = ManifestTerrainEntry()
    assert terrain.heightmap_path == "terrain/heightmap_16bit.png"
    assert terrain.biome_map_path == "terrain/biome_map.png"
    assert terrain.splatmap_paths == []
    assert terrain.placement_map_paths == []


def test_planet_manifest_version():
    manifest = PlanetManifest(
        seed=42,
        planet_class="volcanic",
        biomes=["volcanic_badlands"],
        assets=[],
        terrain=ManifestTerrainEntry(),
        materials=[],
    )
    assert manifest.version == "1.0"


# ---------- Generator tests ----------


def test_generate_manifest_from_spec():
    spec = make_test_spec()
    results = make_sample_asset_results()
    gen = ManifestGenerator()
    manifest = gen.generate(spec, results)

    assert manifest.seed == 42
    assert manifest.planet_class == "volcanic"
    assert set(manifest.biomes) == {"volcanic_badlands", "frozen_tundra"}
    assert manifest.total_asset_count == 2
    assert len(manifest.assets) == 2


def test_generate_manifest_empty_results():
    spec = make_test_spec()
    gen = ManifestGenerator()
    manifest = gen.generate(spec, [])

    assert manifest.total_asset_count == 0
    assert len(manifest.assets) == 0
    # Should still be a valid manifest with biomes from spec
    assert len(manifest.biomes) == 2


def test_generate_manifest_sets_timestamp():
    spec = make_test_spec()
    gen = ManifestGenerator()
    manifest = gen.generate(spec, [])

    assert manifest.generation_timestamp != ""
    # Should be a valid ISO timestamp (contains 'T' separator)
    assert "T" in manifest.generation_timestamp


def test_write_and_load_manifest(tmp_path):
    spec = make_test_spec()
    results = make_sample_asset_results()
    gen = ManifestGenerator()
    manifest = gen.generate(spec, results)

    out_file = tmp_path / "manifest.json"
    written_path = gen.write_manifest(manifest, out_file)

    assert written_path == out_file
    assert out_file.exists()

    loaded = gen.load_manifest(out_file)
    assert loaded.seed == manifest.seed
    assert loaded.planet_class == manifest.planet_class
    assert loaded.total_asset_count == manifest.total_asset_count
    assert len(loaded.assets) == len(manifest.assets)
    assert loaded.version == "1.0"


def test_manifest_asset_entry_custom_collision():
    entry = ManifestAssetEntry(
        asset_id="SM_FrozTun_Fauna_IceBeetle_A",
        category="fauna",
        biome="frozen_tundra",
        mesh_path="assets/fauna/SM_FrozTun_Fauna_IceBeetle_A.fbx",
        texture_paths=["assets/fauna/SM_FrozTun_Fauna_IceBeetle_A_albedo.png"],
        collision_type="capsule",
        placement_biomes=["frozen_tundra"],
    )
    assert entry.collision_type == "capsule"
    assert entry.category == "fauna"


def test_generate_manifest_material_entries():
    spec = make_test_spec()
    results = make_sample_asset_results()
    materials = make_sample_material_entries()
    gen = ManifestGenerator()
    manifest = gen.generate(spec, results, material_entries=materials)

    assert len(manifest.materials) == 1
    mat = manifest.materials[0]
    assert mat.material_id == "M_VolcBad_Ground"
    assert mat.biome == "volcanic_badlands"
    assert mat.albedo_path == "materials/M_VolcBad_Ground_albedo.png"
    assert mat.normal_path == "materials/M_VolcBad_Ground_normal.png"
    assert mat.roughness_path == "materials/M_VolcBad_Ground_roughness.png"
    assert "emissive" in mat.additional_maps
