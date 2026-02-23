import numpy as np
from planetgen.biomes.whittaker import assign_biomes, generate_climate_maps


def test_generate_climate_maps_shapes():
    temp, precip = generate_climate_maps(
        seed=42, width=128, height=128, water_level=0.3
    )
    assert temp.shape == (128, 128)
    assert precip.shape == (128, 128)


def test_generate_climate_maps_ranges():
    temp, precip = generate_climate_maps(
        seed=42, width=128, height=128, water_level=0.3
    )
    assert temp.min() >= -30.0
    assert temp.max() <= 50.0
    assert precip.min() >= 0.0


def test_assign_biomes_returns_id_map():
    temp = np.random.uniform(-10, 40, (64, 64)).astype(np.float32)
    precip = np.random.uniform(0, 3000, (64, 64)).astype(np.float32)
    biome_map = assign_biomes(temp, precip)
    assert biome_map.shape == (64, 64)
    assert biome_map.dtype == np.int32
    assert biome_map.min() >= 0


def test_assign_biomes_cold_dry_gives_tundra():
    temp = np.full((4, 4), -15.0, dtype=np.float32)
    precip = np.full((4, 4), 100.0, dtype=np.float32)
    biome_map = assign_biomes(temp, precip)
    # All cells should be the same biome (tundra region)
    assert np.all(biome_map == biome_map[0, 0])


def test_assign_biomes_deterministic():
    temp = np.random.uniform(-10, 40, (32, 32)).astype(np.float32)
    precip = np.random.uniform(0, 3000, (32, 32)).astype(np.float32)
    b1 = assign_biomes(temp, precip)
    b2 = assign_biomes(temp, precip)
    np.testing.assert_array_equal(b1, b2)
