from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from planetgen.textures.pbr_extractor import PBRMapSet
from planetgen.storage.naming import texture_name


@dataclass
class TextureExportResult:
    base_name: str
    exported_maps: dict[str, str] = field(default_factory=dict)
    resolution: int = 1024
    all_required_present: bool = False
    missing_maps: list[str] = field(default_factory=list)


_MAP_TYPE_LABELS = {
    "albedo": "Albedo",
    "normal": "Normal",
    "roughness": "Roughness",
    "metallic": "Metallic",
    "ao": "AO",
    "height": "Height",
    "emissive": "Emissive",
}

REQUIRED_MAPS = ["albedo", "normal", "roughness"]


def export_pbr_set(
    pbr: PBRMapSet,
    base_name: str,
    output_dir: Path,
    resolution: int = 1024,
    required: list[str] | None = None,
    write_metadata: bool = False,
) -> TextureExportResult:
    """Export a PBR map set with proper naming to the output directory.

    Copies each texture file to the output dir with the naming convention:
    T_[BaseName]_[MapType]_[Resolution]
    """
    required = required or REQUIRED_MAPS
    output_dir.mkdir(parents=True, exist_ok=True)

    exported: dict[str, str] = {}
    missing: list[str] = []

    for map_type in ["albedo", "normal", "roughness", "metallic", "ao", "height", "emissive"]:
        src_path_str = getattr(pbr, map_type, None)
        if src_path_str is None:
            if map_type in required:
                missing.append(map_type)
            continue

        src_path = Path(src_path_str)
        if not src_path.exists():
            if map_type in required:
                missing.append(map_type)
            continue

        # Build output filename
        label = _MAP_TYPE_LABELS.get(map_type, map_type.capitalize())
        out_name = texture_name(base_name, label, resolution) + src_path.suffix
        out_path = output_dir / out_name

        shutil.copy2(src_path, out_path)
        exported[map_type] = str(out_path)

    all_present = len(missing) == 0

    if write_metadata:
        meta = {
            "base_name": base_name,
            "resolution": resolution,
            "maps": {k: str(Path(v).name) for k, v in exported.items()},
            "all_required_present": all_present,
            "missing": missing,
        }
        meta_path = output_dir / f"{base_name}_textures.json"
        meta_path.write_text(json.dumps(meta, indent=2))

    return TextureExportResult(
        base_name=base_name,
        exported_maps=exported,
        resolution=resolution,
        all_required_present=all_present,
        missing_maps=missing,
    )


class TextureExporter:
    """Batch texture exporter for planet assets."""

    def __init__(self, output_base: Path):
        self.output_base = output_base

    def export_asset_textures(
        self,
        pbr: PBRMapSet,
        biome: str,
        category: str,
        name: str,
        variant: str = "A",
        resolution: int = 1024,
    ) -> TextureExportResult:
        """Export PBR textures for a specific asset with full naming."""
        from planetgen.storage.naming import _pascal_case
        base_name = f"{_pascal_case(biome)}_{_pascal_case(category)}_{_pascal_case(name)}_{variant}"
        output_dir = self.output_base / biome / category
        return export_pbr_set(
            pbr=pbr,
            base_name=base_name,
            output_dir=output_dir,
            resolution=resolution,
            write_metadata=True,
        )
