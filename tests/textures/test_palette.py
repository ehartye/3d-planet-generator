import numpy as np
import pytest
from planetgen.textures.palette import (
    PaletteChecker,
    analyze_compliance,
    snap_to_palette,
)
from planetgen.spec.schema import ColorPalette


@pytest.fixture
def sample_palette():
    return ColorPalette(
        primary_hue_range=[0, 60],        # reds/oranges
        secondary_hue_range=[180, 240],    # blues
        saturation_range=[0.3, 0.9],
        value_range=[0.2, 0.8],
    )


def test_analyze_compliance_all_in_range(sample_palette):
    # Create image entirely within palette (red-orange, mid saturation, mid value)
    # HSV: H=30 (orange), S=0.5, V=0.5
    h = np.full((64, 64), 30, dtype=np.float32)
    s = np.full((64, 64), 0.5, dtype=np.float32)
    v = np.full((64, 64), 0.5, dtype=np.float32)
    hsv = np.stack([h, s, v], axis=-1)

    result = analyze_compliance(hsv, sample_palette)
    assert result.compliance_ratio >= 0.99
    assert result.passes(threshold=0.85)


def test_analyze_compliance_out_of_range(sample_palette):
    # Hue=120 (green) is outside both [0,60] and [180,240]
    h = np.full((64, 64), 120, dtype=np.float32)
    s = np.full((64, 64), 0.5, dtype=np.float32)
    v = np.full((64, 64), 0.5, dtype=np.float32)
    hsv = np.stack([h, s, v], axis=-1)

    result = analyze_compliance(hsv, sample_palette)
    assert result.compliance_ratio < 0.01
    assert not result.passes(threshold=0.85)


def test_analyze_compliance_mixed(sample_palette):
    # 90% in range, 10% out of range
    h = np.full((100, 100), 30, dtype=np.float32)  # in range
    h[0:10, :] = 120  # 10% out of range (green)
    s = np.full((100, 100), 0.5, dtype=np.float32)
    v = np.full((100, 100), 0.5, dtype=np.float32)
    hsv = np.stack([h, s, v], axis=-1)

    result = analyze_compliance(hsv, sample_palette)
    assert 0.85 <= result.compliance_ratio <= 0.95
    assert result.passes(threshold=0.85)


def test_snap_to_palette(sample_palette):
    # Start with out-of-range hue=120 (green)
    h = np.full((32, 32), 120, dtype=np.float32)
    s = np.full((32, 32), 0.5, dtype=np.float32)
    v = np.full((32, 32), 0.5, dtype=np.float32)
    hsv = np.stack([h, s, v], axis=-1)

    snapped = snap_to_palette(hsv, sample_palette)

    # After snapping, compliance should be 100%
    result = analyze_compliance(snapped, sample_palette)
    assert result.compliance_ratio >= 0.99


def test_palette_checker_from_rgb_image(sample_palette):
    # Create a simple RGB image (orange-ish: R=200, G=100, B=50)
    rgb = np.full((32, 32, 3), [200, 100, 50], dtype=np.uint8)

    checker = PaletteChecker(sample_palette)
    result = checker.check_image(rgb)
    assert result.compliance_ratio > 0.0  # At least some compliance
