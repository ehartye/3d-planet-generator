from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from planetgen.spec.schema import PlanetSpec
from planetgen.generation.flora_concept import BIOME_FLORA_TYPES
from planetgen.storage.naming import asset_name


class FloraGenerationPath(Enum):
    LSYSTEM = "lsystem"
    AI_3D = "ai_3d"


DENSITY_MULTIPLIER = {
    "sparse": 1,
    "medium": 2,
    "dense": 3,
}

VARIANTS = ["A", "B", "C", "D"]

# Maps specific biome type keywords to BIOME_FLORA_TYPES category keys.
# This supplements the direct substring match when the category name
# does not appear verbatim in the biome type string.
_BIOME_CATEGORY_ALIASES: dict[str, str] = {
    "lava": "volcanic",
    "magma": "volcanic",
    "ash": "volcanic",
    "caldera": "volcanic",
    "ice": "frozen",
    "snow": "frozen",
    "glacier": "frozen",
    "tundra": "frozen",
    "sand": "desert",
    "dune": "desert",
    "arid": "desert",
    "dust": "desert",
    "jungle": "lush",
    "forest": "lush",
    "swamp": "lush",
    "meadow": "lush",
    "rain": "lush",
    "crystal": "crystal",
    "gem": "crystal",
    "prism": "crystal",
    "toxic": "toxic",
    "acid": "toxic",
    "poison": "toxic",
    "fungal": "fungal",
    "mushroom": "fungal",
    "spore": "fungal",
    "metallic": "metallic",
    "iron": "metallic",
    "rust": "metallic",
    "copper": "metallic",
}


@dataclass
class FloraTask:
    """A single flora generation task."""
    biome: str
    flora_type: str
    variant: str = "A"
    planet_seed: int = 0
    path: FloraGenerationPath = FloraGenerationPath.LSYSTEM
    traits: list[str] = field(default_factory=list)
    height_meters: float = 2.0
    lsystem_preset: str | None = None

    @property
    def asset_id(self) -> str:
        return asset_name(self.biome, "Flora", self.flora_type, self.variant)


def _match_biome_category(biome_type: str) -> str | None:
    """Match a specific biome type to a flora category key.

    First tries direct substring match (category name in biome type),
    then falls back to keyword aliases for indirect matches like
    'lava_fields' -> 'volcanic'.
    """
    # Direct match: category key appears in the biome type string
    for category in BIOME_FLORA_TYPES:
        if category in biome_type:
            return category

    # Alias match: check biome type tokens against known keywords
    for keyword, category in _BIOME_CATEGORY_ALIASES.items():
        if keyword in biome_type:
            return category

    return None


# Map complexity + general type to L-system presets
_LSYSTEM_PRESET_MAP = {
    "fern": "grass",
    "shrub": "bush",
    "moss": "grass",
    "grass": "grass",
    "cactus": "simple_tree",
    "flower": "grass",
    "creeper": "grass",
    "web": "grass",
}


def _select_lsystem_preset(flora_type: str) -> str:
    """Pick an L-system preset based on the flora type name."""
    for keyword, preset in _LSYSTEM_PRESET_MAP.items():
        if keyword in flora_type:
            return preset
    return "simple_tree"


class FloraDecomposer:
    """Decomposes a planet spec into individual flora generation tasks."""

    def decompose(self, spec: PlanetSpec) -> list[FloraTask]:
        """Generate flora tasks for all biomes in the spec."""
        density_mult = DENSITY_MULTIPLIER.get(spec.flora_density, 2)
        tasks: list[FloraTask] = []

        for biome in spec.biomes:
            category = _match_biome_category(biome.type)
            if category is None:
                # Unknown biome category -- use a default set
                flora_defs = [
                    {"type": "generic_plant", "traits": ["alien"], "height": 2.0, "complexity": "simple"},
                    {"type": "generic_tree", "traits": ["tall", "alien"], "height": 6.0, "complexity": "complex"},
                ]
            else:
                flora_defs = BIOME_FLORA_TYPES[category]

            for flora_def in flora_defs:
                complexity = flora_def.get("complexity", "simple")
                path = (
                    FloraGenerationPath.LSYSTEM
                    if complexity == "simple"
                    else FloraGenerationPath.AI_3D
                )

                # Number of variants based on density and biome coverage
                num_variants = max(1, int(density_mult * biome.coverage * 2))
                num_variants = min(num_variants, len(VARIANTS))

                for i in range(num_variants):
                    task = FloraTask(
                        biome=biome.type,
                        flora_type=flora_def["type"],
                        variant=VARIANTS[i],
                        planet_seed=spec.seed,
                        path=path,
                        traits=flora_def.get("traits", []),
                        height_meters=flora_def.get("height", 2.0),
                    )

                    if path == FloraGenerationPath.LSYSTEM:
                        task.lsystem_preset = _select_lsystem_preset(flora_def["type"])

                    tasks.append(task)

        return tasks
