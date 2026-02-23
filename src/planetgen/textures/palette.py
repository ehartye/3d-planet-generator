from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from planetgen.spec.schema import ColorPalette


@dataclass
class ComplianceResult:
    compliance_ratio: float
    total_pixels: int
    compliant_pixels: int
    hue_histogram: np.ndarray | None = None

    def passes(self, threshold: float = 0.85) -> bool:
        return self.compliance_ratio >= threshold


def _rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    """Convert RGB image (uint8 or float [0,1]) to HSV.

    Returns HSV with H in [0, 360], S in [0, 1], V in [0, 1].
    """
    if rgb.dtype == np.uint8:
        rgb = rgb.astype(np.float32) / 255.0

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin

    # Hue
    hue = np.zeros_like(r)
    mask_r = (cmax == r) & (delta > 0)
    mask_g = (cmax == g) & (delta > 0)
    mask_b = (cmax == b) & (delta > 0)

    hue[mask_r] = 60.0 * (((g[mask_r] - b[mask_r]) / delta[mask_r]) % 6)
    hue[mask_g] = 60.0 * (((b[mask_g] - r[mask_g]) / delta[mask_g]) + 2)
    hue[mask_b] = 60.0 * (((r[mask_b] - g[mask_b]) / delta[mask_b]) + 4)

    # Saturation
    sat = np.where(cmax > 0, delta / cmax, 0.0)

    # Value
    val = cmax

    return np.stack([hue, sat, val], axis=-1).astype(np.float32)


def _in_hue_range(hue: np.ndarray, hue_min: float, hue_max: float) -> np.ndarray:
    """Check if hue values fall within range, handling wraparound."""
    if hue_min <= hue_max:
        return (hue >= hue_min) & (hue <= hue_max)
    else:
        # Wraparound case (e.g., range [350, 10])
        return (hue >= hue_min) | (hue <= hue_max)


def analyze_compliance(
    hsv: np.ndarray, palette: ColorPalette
) -> ComplianceResult:
    """Analyze what fraction of pixels fall within the palette's HSV ranges.

    Args:
        hsv: Image in HSV format with H in [0, 360], S in [0, 1], V in [0, 1].
        palette: The target color palette.

    Returns:
        ComplianceResult with ratio and pixel counts.
    """
    h = hsv[..., 0]
    s = hsv[..., 1]
    v = hsv[..., 2]

    # Hue check: in primary OR secondary range
    in_primary = _in_hue_range(h, palette.primary_hue_range[0], palette.primary_hue_range[1])
    in_secondary = _in_hue_range(h, palette.secondary_hue_range[0], palette.secondary_hue_range[1])
    hue_ok = in_primary | in_secondary

    # Saturation and value check
    s_ok = (s >= palette.saturation_range[0]) & (s <= palette.saturation_range[1])
    v_ok = (v >= palette.value_range[0]) & (v <= palette.value_range[1])

    compliant = hue_ok & s_ok & v_ok
    total = h.size
    num_compliant = int(np.sum(compliant))

    return ComplianceResult(
        compliance_ratio=num_compliant / total if total > 0 else 0.0,
        total_pixels=total,
        compliant_pixels=num_compliant,
    )


def snap_to_palette(
    hsv: np.ndarray, palette: ColorPalette
) -> np.ndarray:
    """Snap out-of-range pixels to the nearest palette boundary.

    Modifies H, S, V independently to bring them into range.
    """
    result = hsv.copy()
    h = result[..., 0]
    s = result[..., 1]
    v = result[..., 2]

    # Snap hue: find closest hue range boundary
    in_primary = _in_hue_range(h, palette.primary_hue_range[0], palette.primary_hue_range[1])
    in_secondary = _in_hue_range(h, palette.secondary_hue_range[0], palette.secondary_hue_range[1])
    hue_ok = in_primary | in_secondary

    if not np.all(hue_ok):
        # For out-of-range hues, snap to nearest range midpoint
        primary_mid = (palette.primary_hue_range[0] + palette.primary_hue_range[1]) / 2
        secondary_mid = (palette.secondary_hue_range[0] + palette.secondary_hue_range[1]) / 2

        # Compute distance to each midpoint (circular distance)
        dist_primary = np.minimum(
            np.abs(h - primary_mid),
            360 - np.abs(h - primary_mid),
        )
        dist_secondary = np.minimum(
            np.abs(h - secondary_mid),
            360 - np.abs(h - secondary_mid),
        )

        # Snap to whichever range midpoint is closer
        snap_mask = ~hue_ok
        use_primary = dist_primary <= dist_secondary
        h[snap_mask & use_primary] = primary_mid
        h[snap_mask & ~use_primary] = secondary_mid

    # Snap saturation
    s[:] = np.clip(s, palette.saturation_range[0], palette.saturation_range[1])

    # Snap value
    v[:] = np.clip(v, palette.value_range[0], palette.value_range[1])

    result[..., 0] = h
    result[..., 1] = s
    result[..., 2] = v
    return result


class PaletteChecker:
    """Convenience wrapper for checking RGB images against a palette."""

    def __init__(self, palette: ColorPalette):
        self.palette = palette

    def check_image(self, rgb: np.ndarray) -> ComplianceResult:
        """Check an RGB image (uint8 or float) against the palette."""
        hsv = _rgb_to_hsv(rgb)
        return analyze_compliance(hsv, self.palette)

    def enforce(self, rgb: np.ndarray) -> np.ndarray:
        """Snap an RGB image to the palette and return the corrected RGB."""
        hsv = _rgb_to_hsv(rgb)
        snapped = snap_to_palette(hsv, self.palette)
        # Note: would need HSV->RGB conversion for actual use
        # For now, return the snapped HSV (RGB conversion can be added later)
        return snapped
