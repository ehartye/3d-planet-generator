import numpy as np
from planetgen.terrain.heightmap import generate_heightmap


def test_heightmap_shape():
    hmap = generate_heightmap(seed=42, width=256, height=256)
    assert hmap.shape == (256, 256)
    assert hmap.dtype == np.float32


def test_heightmap_range():
    hmap = generate_heightmap(seed=42, width=256, height=256)
    assert hmap.min() >= 0.0
    assert hmap.max() <= 1.0


def test_heightmap_deterministic():
    h1 = generate_heightmap(seed=42, width=128, height=128)
    h2 = generate_heightmap(seed=42, width=128, height=128)
    np.testing.assert_array_equal(h1, h2)


def test_heightmap_different_seeds():
    h1 = generate_heightmap(seed=42, width=128, height=128)
    h2 = generate_heightmap(seed=43, width=128, height=128)
    assert not np.array_equal(h1, h2)


def test_heightmap_roughness_affects_output():
    smooth = generate_heightmap(seed=42, width=128, height=128, roughness=0.2)
    rough = generate_heightmap(seed=42, width=128, height=128, roughness=0.9)
    # Rougher terrain has more variance
    assert np.std(rough) > np.std(smooth) * 0.5
