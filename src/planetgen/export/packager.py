"""Planet package assembler -- creates directory trees, writes specs, and zips.

This is the final export step: it organises all generated assets, terrain data,
materials, previews, and UE import metadata into the canonical planet package
directory structure and optionally compresses the result into a zip archive.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from planetgen.spec.schema import PlanetSpec

# ---------------------------------------------------------------------------
# Package layout
# ---------------------------------------------------------------------------

PACKAGE_SUBDIRS: list[str] = [
    "terrain",
    "terrain/placement_maps",
    "assets/flora",
    "assets/fauna",
    "assets/minerals",
    "assets/structures",
    "assets/scatter",
    "materials/terrain",
    "previews",
    "previews/biome_previews",
    "previews/asset_thumbnails",
    "unreal_import",
]

# ---------------------------------------------------------------------------
# Content inventory
# ---------------------------------------------------------------------------


@dataclass
class PackageContents:
    """Inventory of files found inside a planet package directory."""

    spec_path: Path | None = None
    manifest_path: Path | None = None
    terrain_files: list[Path] = field(default_factory=list)
    asset_files: list[Path] = field(default_factory=list)
    material_files: list[Path] = field(default_factory=list)
    preview_files: list[Path] = field(default_factory=list)
    import_config_path: Path | None = None
    data_table_path: Path | None = None

    @property
    def total_files(self) -> int:
        """Count every non-None path plus all list lengths."""
        count = 0
        for optional in (
            self.spec_path,
            self.manifest_path,
            self.import_config_path,
            self.data_table_path,
        ):
            if optional is not None:
                count += 1
        count += len(self.terrain_files)
        count += len(self.asset_files)
        count += len(self.material_files)
        count += len(self.preview_files)
        return count


# ---------------------------------------------------------------------------
# Packager
# ---------------------------------------------------------------------------


class PlanetPackager:
    """High-level helper that assembles a planet package on disk."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)

    # -- directory scaffold -------------------------------------------------

    def create_package_structure(self, seed: int) -> Path:
        """Create the full directory tree for a planet package.

        Returns the planet root directory ``base_dir / {seed}``.
        """
        planet_dir = self.base_dir / str(seed)
        for sub in PACKAGE_SUBDIRS:
            (planet_dir / sub).mkdir(parents=True, exist_ok=True)
        return planet_dir

    # -- spec ---------------------------------------------------------------

    def write_spec(self, planet_dir: Path, spec: PlanetSpec) -> Path:
        """Serialize *spec* as ``spec.json`` inside *planet_dir*.

        Returns the path to the written file.
        """
        spec_path = planet_dir / "spec.json"
        spec_path.write_text(spec.model_dump_json(indent=2), encoding="utf-8")
        return spec_path

    # -- content collection -------------------------------------------------

    def collect_contents(self, planet_dir: Path) -> PackageContents:
        """Scan *planet_dir* and return a :class:`PackageContents` inventory."""
        contents = PackageContents()

        # Root-level files
        spec_file = planet_dir / "spec.json"
        if spec_file.is_file():
            contents.spec_path = spec_file

        manifest_file = planet_dir / "manifest.json"
        if manifest_file.is_file():
            contents.manifest_path = manifest_file

        # Terrain files
        terrain_dir = planet_dir / "terrain"
        if terrain_dir.is_dir():
            contents.terrain_files = sorted(
                p for p in terrain_dir.rglob("*") if p.is_file()
            )

        # Asset files
        assets_dir = planet_dir / "assets"
        if assets_dir.is_dir():
            contents.asset_files = sorted(
                p for p in assets_dir.rglob("*") if p.is_file()
            )

        # Material files
        materials_dir = planet_dir / "materials"
        if materials_dir.is_dir():
            contents.material_files = sorted(
                p for p in materials_dir.rglob("*") if p.is_file()
            )

        # Preview files
        previews_dir = planet_dir / "previews"
        if previews_dir.is_dir():
            contents.preview_files = sorted(
                p for p in previews_dir.rglob("*") if p.is_file()
            )

        # Unreal import files
        ue_dir = planet_dir / "unreal_import"
        if ue_dir.is_dir():
            for f in sorted(ue_dir.rglob("*")):
                if not f.is_file():
                    continue
                if f.suffix == ".json":
                    contents.import_config_path = f
                elif f.suffix == ".csv":
                    contents.data_table_path = f

        return contents

    # -- zip ----------------------------------------------------------------

    def create_zip(
        self,
        planet_dir: Path,
        output_path: Path | None = None,
    ) -> Path:
        """Create a zip archive of *planet_dir*.

        If *output_path* is ``None``, the archive is written to
        ``{planet_dir}.zip``.  Returns the path to the created zip file.
        """
        if output_path is None:
            output_path = planet_dir.with_suffix(".zip")

        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(planet_dir.rglob("*")):
                if file_path.is_file():
                    arcname = file_path.relative_to(planet_dir.parent)
                    zf.write(file_path, arcname)

        return output_path

    # -- validation ---------------------------------------------------------

    def validate_package(self, planet_dir: Path) -> dict:
        """Check whether *planet_dir* contains the required files.

        Returns a dict with keys:

        * ``valid`` -- ``True`` when all **required** files are present.
        * ``missing`` -- list of required file names that are absent.
        * ``warnings`` -- list of human-readable warnings for recommended but
          absent files.
        """
        required = ["spec.json"]
        recommended = ["manifest.json", "terrain/heightmap_16bit.png"]

        missing: list[str] = []
        for name in required:
            if not (planet_dir / name).is_file():
                missing.append(name)

        warnings: list[str] = []
        for name in recommended:
            if not (planet_dir / name).is_file():
                warnings.append(f"Recommended file missing: {name}")

        return {
            "valid": len(missing) == 0,
            "missing": missing,
            "warnings": warnings,
        }
