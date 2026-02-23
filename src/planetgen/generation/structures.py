from __future__ import annotations

from dataclasses import dataclass, field

from planetgen.spec.schema import PlanetSpec
from planetgen.generation.structure_concept import BIOME_STRUCTURE_TYPES
from planetgen.storage.naming import asset_name


# Maps specific biome type keywords to BIOME_STRUCTURE_TYPES category keys.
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


_DEFAULT_STRUCTURE_DEFS: list[dict] = [
    {"type": "ancient_ruin", "traits": ["weathered", "mysterious"], "size": (4, 4, 3)},
]


@dataclass
class StructureTask:
    """A single structure generation task."""

    biome: str
    structure_type: str
    variant: str = "A"
    planet_seed: int = 0
    traits: list[str] = field(default_factory=list)
    size_meters: tuple[float, float, float] = (4, 4, 4)

    @property
    def asset_id(self) -> str:
        return asset_name(self.biome, "Structure", self.structure_type, self.variant)

    def build_prompt(self) -> str:
        biome_desc = self.biome.replace("_", " ")
        traits_desc = ", ".join(self.traits) if self.traits else "weathered, ancient"
        w, d, h = self.size_meters
        return (
            f"Isometric 3/4 view concept art of a {self.structure_type.replace('_', ' ')}, "
            f"{biome_desc} biome, {traits_desc}, "
            f"approximately {w:.0f}x{d:.0f}x{h:.0f} meters, "
            f"stylized game asset, "
            f"clean white background, "
            f"highly detailed architecture, sharp edges, "
            f"single isolated structure, top-down isometric perspective, "
            f"game environment prop"
        )


def _match_biome_category(biome_type: str) -> str | None:
    """Match a specific biome type to a structure category key.

    First tries direct substring match (category name in biome type),
    then falls back to keyword aliases for indirect matches like
    'lava_fields' -> 'volcanic'.
    """
    # Direct match: category key appears in the biome type string
    for category in BIOME_STRUCTURE_TYPES:
        if category in biome_type:
            return category

    # Alias match: check biome type tokens against known keywords
    for keyword, category in _BIOME_CATEGORY_ALIASES.items():
        if keyword in biome_type:
            return category

    return None


class StructureDecomposer:
    """Decomposes a planet spec into individual structure generation tasks."""

    VARIANTS = ["A", "B"]

    def decompose(self, spec: PlanetSpec) -> list[StructureTask]:
        """Generate structure tasks for all biomes in the spec."""
        tasks: list[StructureTask] = []

        for biome in spec.biomes:
            category = _match_biome_category(biome.type)
            if category is None:
                structure_defs = _DEFAULT_STRUCTURE_DEFS
            else:
                structure_defs = BIOME_STRUCTURE_TYPES[category]

            for structure_def in structure_defs:
                # Number of variants scales with biome coverage
                num_variants = max(1, int(biome.coverage * 3))
                num_variants = min(num_variants, len(self.VARIANTS))

                for i in range(num_variants):
                    task = StructureTask(
                        biome=biome.type,
                        structure_type=structure_def["type"],
                        variant=self.VARIANTS[i],
                        planet_seed=spec.seed,
                        traits=structure_def.get("traits", []),
                        size_meters=structure_def.get("size", (4, 4, 4)),
                    )
                    tasks.append(task)

        return tasks
