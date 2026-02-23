from __future__ import annotations

import numpy as np

from planetgen.terrain.heightmap import generate_heightmap

# Whittaker biome lookup table
# Each entry: (temp_min, temp_max, precip_min, precip_max, biome_id, biome_name)
WHITTAKER_TABLE = [
    (-30, -5, 0, 500, 0, "arctic_tundra"),
    (-30, -5, 500, 5000, 1, "arctic_ice"),
    (-5, 5, 0, 500, 2, "cold_desert"),
    (-5, 5, 500, 1500, 3, "taiga"),
    (-5, 5, 1500, 5000, 4, "snow_forest"),
    (5, 15, 0, 500, 5, "temperate_grassland"),
    (5, 15, 500, 1500, 6, "temperate_forest"),
    (5, 15, 1500, 3000, 7, "temperate_rainforest"),
    (5, 15, 3000, 5000, 8, "wetlands"),
    (15, 25, 0, 500, 9, "arid_desert"),
    (15, 25, 500, 1500, 10, "savanna"),
    (15, 25, 1500, 3000, 11, "tropical_forest"),
    (15, 25, 3000, 5000, 12, "tropical_rainforest"),
    (25, 50, 0, 500, 13, "hot_desert"),
    (25, 50, 500, 1500, 14, "tropical_savanna"),
    (25, 50, 1500, 3000, 15, "tropical_jungle"),
    (25, 50, 3000, 5000, 16, "tropical_swamp"),
]

BIOME_NAMES = {entry[4]: entry[5] for entry in WHITTAKER_TABLE}


def generate_climate_maps(
    seed: int,
    width: int,
    height: int,
    water_level: float = 0.3,
) -> tuple[np.ndarray, np.ndarray]:
    """Generate temperature and precipitation maps.

    Temperature driven by latitude (y-axis) + elevation.
    Precipitation driven by separate noise layer.
    """
    # Temperature: warmest at equator (y=height/2), coldest at poles
    y_coords = np.arange(height, dtype=np.float32)
    latitude_factor = np.abs(y_coords - height / 2) / (height / 2)  # 0=equator, 1=pole
    base_temp = 40.0 - latitude_factor * 60.0  # +40 at equator, -20 at poles
    temperature = np.broadcast_to(base_temp[:, None], (height, width)).copy()

    # Add elevation cooling
    elevation_noise = generate_heightmap(seed=seed + 1000, width=width, height=height, roughness=0.4)
    temperature -= elevation_noise * 20.0  # Mountains are colder

    # Add local variation
    temp_noise = generate_heightmap(seed=seed + 2000, width=width, height=height, roughness=0.3)
    temperature += (temp_noise - 0.5) * 10.0

    # Clamp temperature to valid Whittaker table range
    temperature = np.clip(temperature, -30.0, 50.0).astype(np.float32)

    # Precipitation: noise-based with orographic effect
    precip_base = generate_heightmap(seed=seed + 3000, width=width, height=height, roughness=0.5)
    precipitation = precip_base * 4000.0  # 0-4000mm range
    precipitation = precipitation.astype(np.float32)

    return temperature, precipitation


def assign_biomes(
    temperature: np.ndarray,
    precipitation: np.ndarray,
) -> np.ndarray:
    """Assign biome IDs using Whittaker diagram lookup."""
    h, w = temperature.shape
    biome_map = np.full((h, w), -1, dtype=np.int32)

    for t_min, t_max, p_min, p_max, biome_id, _ in WHITTAKER_TABLE:
        mask = (
            (temperature >= t_min) & (temperature < t_max) &
            (precipitation >= p_min) & (precipitation < p_max) &
            (biome_map == -1)  # only assign unassigned cells
        )
        biome_map[mask] = biome_id

    # Fallback: assign closest match for any remaining -1 cells
    unassigned = biome_map == -1
    if np.any(unassigned):
        # Default to temperate grassland
        biome_map[unassigned] = 5

    return biome_map
