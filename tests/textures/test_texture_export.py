import json
import numpy as np
import pytest
from pathlib import Path
from PIL import Image
from planetgen.textures.texture_export import (
    TextureExporter,
    TextureExportResult,
    export_pbr_set,
)
from planetgen.textures.pbr_extractor import PBRMapSet


@pytest.fixture
def fake_texture_files(tmp_path):
    """Create fake texture PNG files for testing."""
    files = {}
    for map_type in ["albedo", "normal", "roughness"]:
        path = tmp_path / f"{map_type}.png"
        img = Image.fromarray(np.random.randint(0, 255, (64, 64, 3), dtype=np.uint8))
        img.save(path)
        files[map_type] = str(path)
    return files


def test_export_result_creation():
    result = TextureExportResult(
        base_name="VolcanicBadlands_Ground",
        exported_maps={"albedo": "/out/T_VB_Ground_Albedo_1K.png"},
        resolution=1024,
        all_required_present=True,
    )
    assert result.all_required_present is True
    assert "albedo" in result.exported_maps


def test_export_pbr_set(tmp_path, fake_texture_files):
    pbr = PBRMapSet(
        albedo=fake_texture_files["albedo"],
        normal=fake_texture_files["normal"],
        roughness=fake_texture_files["roughness"],
    )
    output_dir = tmp_path / "export"
    output_dir.mkdir()

    result = export_pbr_set(
        pbr=pbr,
        base_name="VolcanicBadlands_Ground",
        output_dir=output_dir,
        resolution=1024,
    )

    assert result.all_required_present is True
    assert len(result.exported_maps) == 3
    # Check files were actually copied/renamed
    for path in result.exported_maps.values():
        assert Path(path).exists()


def test_export_pbr_set_missing_maps(tmp_path, fake_texture_files):
    # Only albedo — missing normal and roughness files
    pbr = PBRMapSet(albedo=fake_texture_files["albedo"])
    output_dir = tmp_path / "export"
    output_dir.mkdir()

    result = export_pbr_set(
        pbr=pbr,
        base_name="Test_Ground",
        output_dir=output_dir,
        resolution=1024,
    )

    assert result.all_required_present is False
    assert len(result.exported_maps) == 1


def test_export_writes_metadata_sidecar(tmp_path, fake_texture_files):
    pbr = PBRMapSet(
        albedo=fake_texture_files["albedo"],
        normal=fake_texture_files["normal"],
        roughness=fake_texture_files["roughness"],
    )
    output_dir = tmp_path / "export"
    output_dir.mkdir()

    result = export_pbr_set(
        pbr=pbr,
        base_name="Test_Ground",
        output_dir=output_dir,
        resolution=1024,
        write_metadata=True,
    )

    meta_path = output_dir / "Test_Ground_textures.json"
    assert meta_path.exists()
    meta = json.loads(meta_path.read_text())
    assert "albedo" in meta["maps"]
