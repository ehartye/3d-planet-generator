from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

from planetgen.spec.schema import PlanetSpec


class ManifestAssetEntry(BaseModel):
    """Describes a single 3D asset within a planet package."""

    asset_id: str
    category: str  # "flora", "fauna", "mineral", "structure"
    biome: str
    mesh_path: str  # relative path, e.g. "assets/flora/SM_Volcanic_Flora_LavaFern_A.fbx"
    texture_paths: list[str]  # relative paths to PBR textures
    lod_count: int = 2
    poly_count_lod0: int = 0
    has_collision: bool = True
    collision_type: str = "convex_hull"  # or "capsule" for fauna
    nanite_eligible: bool = True
    placement_biomes: list[str]  # which biomes this asset can be placed in


class ManifestTerrainEntry(BaseModel):
    """Describes terrain data files within a planet package."""

    heightmap_path: str = "terrain/heightmap_16bit.png"
    biome_map_path: str = "terrain/biome_map.png"
    splatmap_paths: list[str] = Field(default_factory=list)
    placement_map_paths: list[str] = Field(default_factory=list)


class ManifestMaterialEntry(BaseModel):
    """Describes a PBR material within a planet package."""

    material_id: str
    biome: str
    albedo_path: str
    normal_path: str
    roughness_path: str
    additional_maps: dict[str, str] = Field(default_factory=dict)


class PlanetManifest(BaseModel):
    """Top-level manifest for a planet package -- the UE import contract."""

    version: str = "1.0"
    seed: int
    planet_class: str
    biomes: list[str]  # biome type names
    assets: list[ManifestAssetEntry]
    terrain: ManifestTerrainEntry
    materials: list[ManifestMaterialEntry]
    total_asset_count: int = 0
    generation_timestamp: str = ""


class ManifestGenerator:
    """Builds, writes, and loads PlanetManifest files."""

    def generate(
        self,
        spec: PlanetSpec,
        asset_results: list[dict],
        material_entries: list[dict] | None = None,
    ) -> PlanetManifest:
        """Create a PlanetManifest from a PlanetSpec and generation results.

        Parameters
        ----------
        spec:
            The planet specification driving generation.
        asset_results:
            List of dicts with keys: asset_id, category, biome, mesh_path,
            texture_paths, poly_count, collision_type.  Missing keys get
            sensible defaults.
        material_entries:
            Optional list of dicts describing PBR materials.  Keys match
            ManifestMaterialEntry fields.
        """
        biomes = [b.type for b in spec.biomes]

        assets: list[ManifestAssetEntry] = []
        for r in asset_results:
            entry = ManifestAssetEntry(
                asset_id=r.get("asset_id", ""),
                category=r.get("category", ""),
                biome=r.get("biome", ""),
                mesh_path=r.get("mesh_path", ""),
                texture_paths=r.get("texture_paths", []),
                poly_count_lod0=r.get("poly_count", 0),
                collision_type=r.get("collision_type", "convex_hull"),
                placement_biomes=r.get("placement_biomes", [r.get("biome", "")]),
            )
            assets.append(entry)

        materials: list[ManifestMaterialEntry] = []
        if material_entries:
            for m in material_entries:
                mat = ManifestMaterialEntry(
                    material_id=m.get("material_id", ""),
                    biome=m.get("biome", ""),
                    albedo_path=m.get("albedo_path", ""),
                    normal_path=m.get("normal_path", ""),
                    roughness_path=m.get("roughness_path", ""),
                    additional_maps=m.get("additional_maps", {}),
                )
                materials.append(mat)

        return PlanetManifest(
            seed=spec.seed,
            planet_class=spec.planet_class,
            biomes=biomes,
            assets=assets,
            terrain=ManifestTerrainEntry(),
            materials=materials,
            total_asset_count=len(assets),
            generation_timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def write_manifest(self, manifest: PlanetManifest, output_path: Path) -> Path:
        """Write the manifest as pretty-printed JSON.

        Returns the path written.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            manifest.model_dump_json(indent=2),
            encoding="utf-8",
        )
        return output_path

    def load_manifest(self, path: Path) -> PlanetManifest:
        """Read and validate a manifest JSON file."""
        data = json.loads(path.read_text(encoding="utf-8"))
        return PlanetManifest.model_validate(data)
