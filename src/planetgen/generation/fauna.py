"""Fauna decomposer with ecological niche distribution and biome-aware species generation.

Decomposes a PlanetSpec into individual FaunaTask items, distributing
creatures across biomes proportionally by coverage and assigning ecological
niches based on hostility level.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from planetgen.generation.creature_brief import (
    BIOME_CREATURE_ARCHETYPES,
    select_niche,
)
from planetgen.spec.schema import PlanetSpec
from planetgen.storage.naming import asset_name


# ---------------------------------------------------------------------------
# Biome category matching
# ---------------------------------------------------------------------------

# Maps specific biome type keywords to BIOME_CREATURE_ARCHETYPES category keys.
# Supplements direct substring match when the category name does not appear
# verbatim in the biome type string.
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
    "fungal": "toxic",
    "mushroom": "toxic",
    "spore": "toxic",
    "metallic": "desert",
    "iron": "desert",
    "rust": "desert",
    "copper": "desert",
}


def _match_biome_category(biome_type: str) -> str | None:
    """Match a specific biome type to a creature archetype category key.

    First tries direct substring match (category name in biome type),
    then falls back to keyword aliases for indirect matches like
    ``'lava_fields'`` -> ``'volcanic'``.
    """
    for category in BIOME_CREATURE_ARCHETYPES:
        if category in biome_type:
            return category

    for keyword, category in _BIOME_CATEGORY_ALIASES.items():
        if keyword in biome_type:
            return category

    return None


# ---------------------------------------------------------------------------
# Size distribution by ecological niche
# ---------------------------------------------------------------------------

SIZE_DISTRIBUTION: dict[str, list[str]] = {
    "apex_predator": ["large", "massive"],
    "predator": ["medium", "large"],
    "prey": ["small", "medium"],
    "scavenger": ["small", "medium"],
    "ambient": ["tiny", "small"],
}


def _select_size(niche: str, index: int) -> str:
    """Deterministic size selection based on ecological niche.

    Cycles through the size options for the given niche using modular
    indexing. Falls back to ``"medium"`` for unknown niches.
    """
    sizes = SIZE_DISTRIBUTION.get(niche)
    if sizes is None:
        return "medium"
    return sizes[index % len(sizes)]


# ---------------------------------------------------------------------------
# Niche-based species name suffixes
# ---------------------------------------------------------------------------

NICHE_NAME_SUFFIXES: dict[str, list[str]] = {
    "apex_predator": ["Tyrant", "Overlord", "Alpha"],
    "predator": ["Stalker", "Hunter", "Ravager"],
    "prey": ["Grazer", "Wanderer", "Forager"],
    "scavenger": ["Scavenger", "Lurker", "Scrounger"],
    "ambient": ["Drifter", "Crawler", "Flitter"],
}

_DEFAULT_ARCHETYPE: dict = {
    "name_prefix": "Alien",
    "traits": ["unknown biology"],
    "locomotion": "quadruped",
}


# ---------------------------------------------------------------------------
# FaunaTask dataclass
# ---------------------------------------------------------------------------

@dataclass
class FaunaTask:
    """A single fauna generation task."""

    biome: str
    species_name: str
    ecological_niche: str
    size_category: str = "medium"
    variant: str = "A"
    planet_seed: int = 0
    hostility: str = "low"
    archetype: dict = field(default_factory=dict)

    @property
    def asset_id(self) -> str:
        return asset_name(self.biome, "Fauna", self.species_name, self.variant)


# ---------------------------------------------------------------------------
# FaunaDecomposer
# ---------------------------------------------------------------------------

def _pick_suffix(niche: str, index: int) -> str:
    """Pick a name suffix for the given niche deterministically."""
    suffixes = NICHE_NAME_SUFFIXES.get(niche, ["Beast"])
    return suffixes[index % len(suffixes)]


class FaunaDecomposer:
    """Decomposes a planet spec into individual fauna generation tasks."""

    def decompose(self, spec: PlanetSpec) -> list[FaunaTask]:
        """Generate fauna tasks distributed across biomes by coverage."""
        total_count = spec.fauna_count
        if total_count == 0:
            return []

        # ----- distribute counts proportionally by coverage -----
        biome_counts: list[int] = []
        for biome in spec.biomes:
            count = max(1, round(total_count * biome.coverage))
            biome_counts.append(count)

        # Trim from the biome with the most creatures if over budget
        while sum(biome_counts) > total_count:
            max_idx = biome_counts.index(max(biome_counts))
            biome_counts[max_idx] -= 1

        # ----- generate tasks per biome -----
        tasks: list[FaunaTask] = []
        task_index = 0

        for biome, count in zip(spec.biomes, biome_counts):
            category = _match_biome_category(biome.type)
            if category is None:
                archetypes = [_DEFAULT_ARCHETYPE]
            else:
                archetypes = BIOME_CREATURE_ARCHETYPES[category]

            for i in range(count):
                archetype = archetypes[i % len(archetypes)]
                niche = select_niche(spec.fauna_hostility, task_index)
                size = _select_size(niche, task_index)
                suffix = _pick_suffix(niche, task_index)
                species_name = f"{archetype['name_prefix']} {suffix}"

                task = FaunaTask(
                    biome=biome.type,
                    species_name=species_name,
                    ecological_niche=niche,
                    size_category=size,
                    variant="A",
                    planet_seed=spec.seed,
                    hostility=spec.fauna_hostility,
                    archetype=archetype,
                )
                tasks.append(task)
                task_index += 1

        return tasks
