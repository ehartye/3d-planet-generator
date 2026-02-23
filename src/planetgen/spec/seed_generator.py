from __future__ import annotations

import random

from planetgen.spec.schema import (
    PlanetSpec, BiomeSpec, ColorPalette, TerrainParams,
)

PLANET_CLASSES = [
    "volcanic", "frozen", "desert", "lush", "oceanic", "crystal",
    "toxic", "barren", "fungal", "metallic",
]

BIOME_TYPES = {
    "volcanic": ["lava_fields", "volcanic_badlands", "ash_wastes", "magma_caves", "obsidian_flats"],
    "frozen": ["ice_plains", "frozen_tundra", "glacier_valleys", "snow_peaks", "frost_caverns"],
    "desert": ["sand_dunes", "rocky_desert", "salt_flats", "canyon_lands", "oasis_valleys"],
    "lush": ["dense_jungle", "temperate_forest", "meadow_plains", "river_deltas", "moss_groves"],
    "oceanic": ["shallow_reefs", "deep_ocean", "coastal_cliffs", "kelp_forests", "volcanic_vents"],
    "crystal": ["crystal_fields", "gem_caverns", "prism_peaks", "quartz_desert", "resonance_plains"],
    "toxic": ["acid_bogs", "spore_wastes", "gas_vents", "corrosive_flats", "miasma_jungle"],
    "barren": ["dust_plains", "crater_fields", "dead_riverbeds", "shattered_rock", "void_flats"],
    "fungal": ["mushroom_forest", "spore_meadows", "mycelium_caves", "biolum_swamp", "cap_canopy"],
    "metallic": ["iron_dunes", "rust_canyons", "alloy_plains", "scrap_fields", "magnetic_peaks"],
}

MINERAL_POOLS = {
    "volcanic": ["sulfur", "obsidian", "basite", "pyrite", "volcanic_glass", "magma_crystal"],
    "frozen": ["ice_crystal", "permafrost_ore", "cryo_gem", "frost_iron", "glacial_salt"],
    "desert": ["sandite", "sun_crystal", "dry_mineral", "dust_iron", "heat_stone"],
    "lush": ["verdite", "moss_agate", "river_gold", "life_crystal", "amber"],
    "oceanic": ["pearl", "coral_gem", "sea_salt", "deep_iron", "trench_crystal"],
    "crystal": ["luminite_crystal", "prism_shard", "resonance_gem", "clear_quartz", "rainbow_ore"],
    "toxic": ["venom_crystal", "acid_ore", "spore_mineral", "corrosive_salt", "toxic_gem"],
    "barren": ["dead_rock", "void_mineral", "dust_ore", "ancient_fossil", "meteor_iron"],
    "fungal": ["spore_crystal", "mycelium_ore", "biolum_gem", "decay_mineral", "cap_stone"],
    "metallic": ["raw_iron", "alloy_ore", "magnetic_crystal", "rust_gem", "conductor_ore"],
}

ATMOSPHERES = ["thin", "standard", "thick", "thick_toxic", "corrosive", "none"]
ELEVATIONS = ["sea_level", "low", "mid", "high"]
DENSITIES = ["sparse", "medium", "dense"]
HOSTILITIES = ["none", "low", "medium", "high"]
TECTONIC_LEVELS = ["none", "low", "medium", "high"]


def generate_spec_from_seed(seed: int) -> PlanetSpec:
    rng = random.Random(seed)

    planet_class = rng.choice(PLANET_CLASSES)

    num_biomes = rng.randint(2, 5)
    biome_pool = BIOME_TYPES[planet_class]
    chosen_biomes = rng.sample(biome_pool, min(num_biomes, len(biome_pool)))

    raw_weights = [rng.random() for _ in chosen_biomes]
    total_weight = sum(raw_weights)
    coverages = [round(w / total_weight, 2) for w in raw_weights]
    coverages[-1] = round(1.0 - sum(coverages[:-1]), 2)

    biomes = [
        BiomeSpec(
            type=biome_type,
            coverage=coverage,
            elevation=rng.choice(ELEVATIONS),
        )
        for biome_type, coverage in zip(chosen_biomes, coverages)
    ]

    mineral_pool = MINERAL_POOLS[planet_class]
    minerals = rng.sample(mineral_pool, min(rng.randint(3, 6), len(mineral_pool)))

    base_hue = rng.uniform(0, 360)
    hue_spread = rng.uniform(20, 60)
    secondary_offset = rng.uniform(90, 180)

    palette = ColorPalette(
        primary_hue_range=[round(base_hue, 1), round(base_hue + hue_spread, 1)],
        secondary_hue_range=[
            round((base_hue + secondary_offset) % 360, 1),
            round((base_hue + secondary_offset + hue_spread) % 360, 1),
        ],
        saturation_range=[round(rng.uniform(0.2, 0.5), 2), round(rng.uniform(0.6, 0.95), 2)],
        value_range=[round(rng.uniform(0.15, 0.4), 2), round(rng.uniform(0.6, 0.9), 2)],
    )

    terrain = TerrainParams(
        roughness=round(rng.uniform(0.2, 0.9), 2),
        erosion_intensity=round(rng.uniform(0.1, 0.8), 2),
        tectonic_activity=rng.choice(TECTONIC_LEVELS),
        water_level=round(rng.uniform(0.0, 0.6), 2),
    )

    return PlanetSpec(
        seed=seed,
        planet_class=planet_class,
        star_distance_au=round(rng.uniform(0.3, 3.0), 2),
        gravity_g=round(rng.uniform(0.4, 2.5), 2),
        atmosphere=rng.choice(ATMOSPHERES),
        biomes=biomes,
        flora_density=rng.choice(DENSITIES),
        fauna_hostility=rng.choice(HOSTILITIES),
        fauna_count=rng.randint(4, 20),
        mineral_profile=minerals,
        color_palette=palette,
        terrain_params=terrain,
    )
