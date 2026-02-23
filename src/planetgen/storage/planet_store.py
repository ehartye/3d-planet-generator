from __future__ import annotations

import json
from pathlib import Path

from planetgen.spec.schema import PlanetSpec


class PlanetStore:
    def __init__(self, base_dir: Path | str = "./planets"):
        self.base_dir = Path(base_dir)

    def _planet_dir(self, seed: int) -> Path:
        return self.base_dir / str(seed)

    def create_planet(self, spec: PlanetSpec) -> Path:
        planet_dir = self._planet_dir(spec.seed)
        subdirs = [
            "terrain", "terrain/placement_maps",
            "assets/flora", "assets/fauna", "assets/minerals",
            "assets/structures", "assets/scatter",
            "materials/terrain",
            "previews/biome_previews", "previews/asset_thumbnails",
            "unreal_import",
        ]
        for sub in subdirs:
            (planet_dir / sub).mkdir(parents=True, exist_ok=True)

        spec_path = planet_dir / "spec.json"
        spec_path.write_text(spec.model_dump_json(indent=2))
        return planet_dir

    def load_spec(self, seed: int) -> PlanetSpec:
        spec_path = self._planet_dir(seed) / "spec.json"
        return PlanetSpec.model_validate_json(spec_path.read_text())

    def list_planets(self) -> list[int]:
        if not self.base_dir.exists():
            return []
        seeds = []
        for p in self.base_dir.iterdir():
            if p.is_dir() and (p / "spec.json").exists():
                try:
                    seeds.append(int(p.name))
                except ValueError:
                    pass
        return sorted(seeds)
