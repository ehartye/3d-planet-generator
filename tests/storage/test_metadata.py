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
