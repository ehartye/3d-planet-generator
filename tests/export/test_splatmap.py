"""Tests for splatmap generation, saving, and RGBA packing."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from planetgen.export.splatmap import (
    generate_splatmaps,
    save_splatmaps,
    pack_splatmaps_rgba,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_simple_biome_map() -> np.ndarray:
    """4x4 map with 2 biomes: left half = 0, right half = 1."""
    m = np.zeros((4, 4), dtype=np.int32)
    m[:, 2:] = 1
    return m


def make_three_biome_map() -> np.ndarray:
    """6x6 map with 3 biomes arranged in horizontal bands."""
    m = np.zeros((6, 6), dtype=np.int32)
    m[2:4, :] = 1
    m[4:, :] = 2
    return m


# ---------------------------------------------------------------------------
# generate_splatmaps tests
# ---------------------------------------------------------------------------


def test_generate_splatmaps_basic():
    """2 biomes should produce exactly 2 splatmap layers."""
    bm = make_simple_biome_map()
    layers = generate_splatmaps(bm, num_biomes=2, smooth_radius=0)
    assert len(layers) == 2
    for layer in layers:
        assert layer.shape == bm.shape
        assert layer.dtype == np.float32


def test_splatmaps_binary_no_smooth():
    """With smooth_radius=0 every pixel must be exactly 0.0 or 1.0."""
    bm = make_simple_biome_map()
    layers = generate_splatmaps(bm, num_biomes=2, smooth_radius=0)
    for layer in layers:
        unique = set(np.unique(layer))
        assert unique <= {0.0, 1.0}


def test_splatmaps_sum_to_one():
    """At every pixel, all layers must sum to approximately 1.0."""
    bm = make_simple_biome_map()
    layers = generate_splatmaps(bm, num_biomes=2, smooth_radius=1)
    total = np.sum(layers, axis=0)
    np.testing.assert_allclose(total, 1.0, atol=1e-6)


def test_splatmaps_correct_assignment():
    """Biome 0 pixel should have weight 1.0 in layer 0, 0.0 in layer 1."""
    bm = make_simple_biome_map()
    layers = generate_splatmaps(bm, num_biomes=2, smooth_radius=0)
    # Top-left pixel is biome 0
    assert layers[0][0, 0] == pytest.approx(1.0)
    assert layers[1][0, 0] == pytest.approx(0.0)
    # Top-right pixel is biome 1
    assert layers[0][0, 3] == pytest.approx(0.0)
    assert layers[1][0, 3] == pytest.approx(1.0)


def test_generate_splatmaps_smooth():
    """With smooth_radius=1, transition pixels should be between 0 and 1."""
    bm = make_simple_biome_map()
    layers = generate_splatmaps(bm, num_biomes=2, smooth_radius=1)
    # Column 1 (adjacent to biome boundary at col 2) should be blurred
    # It should have values strictly between 0 and 1 for at least one layer
    col1_vals = layers[0][:, 1]
    assert np.any((col1_vals > 0.0) & (col1_vals < 1.0)), (
        "Expected smoothed transition pixels between 0 and 1"
    )


def test_auto_detect_num_biomes():
    """When num_biomes=None, should detect from biome_map max value."""
    bm = make_three_biome_map()  # max ID = 2 -> 3 biomes
    layers = generate_splatmaps(bm, num_biomes=None, smooth_radius=0)
    assert len(layers) == 3


# ---------------------------------------------------------------------------
# save_splatmaps tests
# ---------------------------------------------------------------------------


def test_save_splatmaps_creates_files(tmp_path: Path):
    """Saved splatmap PNGs should exist on disk."""
    bm = make_simple_biome_map()
    layers = generate_splatmaps(bm, num_biomes=2, smooth_radius=0)
    paths = save_splatmaps(layers, tmp_path)
    for p in paths:
        assert p.exists()
        assert p.suffix == ".png"


def test_save_splatmaps_correct_count(tmp_path: Path):
    """3 biomes should produce 3 PNG files."""
    bm = make_three_biome_map()
    layers = generate_splatmaps(bm, num_biomes=3, smooth_radius=0)
    paths = save_splatmaps(layers, tmp_path, prefix="splat")
    assert len(paths) == 3
    expected_names = {f"splat_layer{i}.png" for i in range(3)}
    actual_names = {p.name for p in paths}
    assert actual_names == expected_names


# ---------------------------------------------------------------------------
# pack_splatmaps_rgba tests
# ---------------------------------------------------------------------------


def test_pack_rgba_four_layers():
    """4 layers should pack into exactly 1 RGBA array of shape (H,W,4)."""
    H, W = 4, 4
    layers = [np.ones((H, W), dtype=np.float32) * (0.25 * i) for i in range(4)]
    packed = pack_splatmaps_rgba(layers)
    assert len(packed) == 1
    assert packed[0].shape == (H, W, 4)
    assert packed[0].dtype == np.uint8


def test_pack_rgba_five_layers():
    """5 layers -> 2 RGBA arrays; second one has 1 real + 3 zero channels."""
    H, W = 4, 4
    layers = [np.ones((H, W), dtype=np.float32) * 0.5 for _ in range(5)]
    packed = pack_splatmaps_rgba(layers)
    assert len(packed) == 2
    assert packed[0].shape == (H, W, 4)
    assert packed[1].shape == (H, W, 4)
    # The second RGBA array's last 3 channels (G, B, A) should be zeros
    np.testing.assert_array_equal(packed[1][:, :, 1], 0)
    np.testing.assert_array_equal(packed[1][:, :, 2], 0)
    np.testing.assert_array_equal(packed[1][:, :, 3], 0)
