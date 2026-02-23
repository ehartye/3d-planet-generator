"""Tests for planetgen.export.packager -- planet package assembly & zip export."""

import json
import zipfile
from pathlib import Path

import pytest

from planetgen.spec.schema import PlanetSpec, BiomeSpec
from planetgen.export.packager import (
    PACKAGE_SUBDIRS,
    PackageContents,
    PlanetPackager,
)


def _make_spec() -> PlanetSpec:
    return PlanetSpec(
        seed=42,
        planet_class="test",
        biomes=[
            BiomeSpec(type="volcanic", coverage=0.6),
            BiomeSpec(type="frozen", coverage=0.4),
        ],
        mineral_profile=["obsidian"],
    )


# ---------- PACKAGE_SUBDIRS ----------


def test_package_subdirs_count():
    assert len(PACKAGE_SUBDIRS) == 12


# ---------- create_package_structure ----------


def test_create_package_structure(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=42)

    assert planet_dir == tmp_path / "42"
    for sub in PACKAGE_SUBDIRS:
        assert (planet_dir / sub).is_dir(), f"Missing subdir: {sub}"


def test_create_package_structure_idempotent(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    p1 = packager.create_package_structure(seed=99)
    p2 = packager.create_package_structure(seed=99)

    assert p1 == p2
    for sub in PACKAGE_SUBDIRS:
        assert (p1 / sub).is_dir()


# ---------- write_spec ----------


def test_write_spec(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=42)
    spec = _make_spec()

    spec_path = packager.write_spec(planet_dir, spec)

    assert spec_path.exists()
    assert spec_path.name == "spec.json"

    data = json.loads(spec_path.read_text(encoding="utf-8"))
    assert data["seed"] == 42
    assert data["planet_class"] == "test"


# ---------- collect_contents ----------


def test_collect_contents_empty(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=1)

    contents = packager.collect_contents(planet_dir)
    assert contents.total_files == 0


def test_collect_contents_with_spec(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=42)
    spec = _make_spec()
    packager.write_spec(planet_dir, spec)

    contents = packager.collect_contents(planet_dir)

    assert contents.spec_path is not None
    assert contents.spec_path.name == "spec.json"
    assert contents.total_files >= 1


# ---------- create_zip ----------


def test_create_zip(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=42)
    spec = _make_spec()
    packager.write_spec(planet_dir, spec)

    zip_out = tmp_path / "output.zip"
    result = packager.create_zip(planet_dir, output_path=zip_out)

    assert result == zip_out
    assert result.exists()
    with zipfile.ZipFile(result, "r") as zf:
        names = zf.namelist()
        assert any("spec.json" in n for n in names)


def test_create_zip_default_path(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=42)
    spec = _make_spec()
    packager.write_spec(planet_dir, spec)

    result = packager.create_zip(planet_dir)

    expected = planet_dir.with_suffix(".zip")
    assert result == expected
    assert result.exists()


# ---------- validate_package ----------


def test_validate_package_valid(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=42)
    spec = _make_spec()
    packager.write_spec(planet_dir, spec)

    result = packager.validate_package(planet_dir)

    assert result["valid"] is True
    assert result["missing"] == []


def test_validate_package_missing_spec(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=42)

    result = packager.validate_package(planet_dir)

    assert result["valid"] is False
    assert "spec.json" in result["missing"]


def test_validate_package_warnings(tmp_path: Path):
    packager = PlanetPackager(tmp_path)
    planet_dir = packager.create_package_structure(seed=42)
    spec = _make_spec()
    packager.write_spec(planet_dir, spec)
    # No manifest.json or heightmap -- should produce warnings

    result = packager.validate_package(planet_dir)

    assert result["valid"] is True
    assert len(result["warnings"]) > 0
    warning_text = " ".join(result["warnings"])
    assert "manifest.json" in warning_text


# ---------- PackageContents.total_files ----------


def test_package_contents_total_files():
    contents = PackageContents(
        spec_path=Path("spec.json"),
        manifest_path=Path("manifest.json"),
        terrain_files=[Path("a.png"), Path("b.png")],
        asset_files=[Path("c.fbx")],
        material_files=[],
        preview_files=[Path("d.png")],
        import_config_path=Path("import_config.json"),
        data_table_path=None,
    )
    # 2 non-None paths (spec, manifest) + 2 terrain + 1 asset + 0 material
    # + 1 preview + 1 import_config + 0 data_table = 7
    assert contents.total_files == 7
