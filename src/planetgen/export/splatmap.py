"""Splatmap generator for Unreal Engine Landscape material weight maps.

Converts a biome-ID map into per-biome weight layers (splatmaps) that the
UE Landscape system can consume.  Each layer is a grayscale image where
pixel intensity represents the material weight for that biome's terrain
material.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image


# ---------------------------------------------------------------------------
# Core generation
# ---------------------------------------------------------------------------


def generate_splatmaps(
    biome_map: np.ndarray,
    num_biomes: int | None = None,
    smooth_radius: int = 1,
) -> list[np.ndarray]:
    """Convert a biome-ID map into per-biome weight layers.

    Parameters
    ----------
    biome_map:
        2-D integer array where each pixel value is a biome ID (0 .. N-1).
    num_biomes:
        Total number of biome layers to produce.  If *None* the count is
        inferred from ``biome_map.max() + 1``.
    smooth_radius:
        Half-size of the box-blur kernel used to soften transitions.
        ``0`` disables smoothing (hard binary masks).

    Returns
    -------
    list[np.ndarray]
        One float32 array per biome, same shape as *biome_map*.  After
        optional smoothing the layers are normalised so they sum to 1.0 at
        every pixel.
    """
    if num_biomes is None:
        num_biomes = int(biome_map.max()) + 1

    # Build binary masks -------------------------------------------------
    layers: list[np.ndarray] = []
    for i in range(num_biomes):
        mask = (biome_map == i).astype(np.float32)
        layers.append(mask)

    # Optional box blur --------------------------------------------------
    if smooth_radius > 0:
        layers = [_box_blur(layer, smooth_radius) for layer in layers]

    # Normalise so all layers sum to 1.0 at every pixel ------------------
    stack = np.stack(layers, axis=0)  # (N, H, W)
    total = stack.sum(axis=0, keepdims=True)
    # Avoid division by zero (should not happen with valid biome maps)
    total = np.where(total == 0.0, 1.0, total)
    stack /= total
    layers = [stack[i] for i in range(num_biomes)]

    return layers


# ---------------------------------------------------------------------------
# Box-blur helper (pure numpy, no scipy dependency)
# ---------------------------------------------------------------------------


def _box_blur(arr: np.ndarray, radius: int) -> np.ndarray:
    """Apply a uniform (box) blur via cumulative sums (pure numpy).

    Uses a two-pass (horizontal then vertical) cumsum approach which is
    both simple and fast -- O(H*W) regardless of kernel size.
    """
    kernel_size = 2 * radius + 1

    # Pad with edge values so the output shape matches the input
    padded = np.pad(arr, pad_width=radius, mode="edge")

    # Horizontal pass (cumsum along columns then difference)
    cs = np.cumsum(padded, axis=1)
    # Insert a leading zero-column for the subtraction
    cs = np.concatenate([np.zeros((cs.shape[0], 1), dtype=cs.dtype), cs], axis=1)
    horiz = (cs[:, kernel_size:] - cs[:, :-kernel_size]) / kernel_size

    # Vertical pass (cumsum along rows then difference)
    cs = np.cumsum(horiz, axis=0)
    cs = np.concatenate([np.zeros((1, cs.shape[1]), dtype=cs.dtype), cs], axis=0)
    result = (cs[kernel_size:, :] - cs[:-kernel_size, :]) / kernel_size

    return result.astype(np.float32)


# ---------------------------------------------------------------------------
# Saving individual layers
# ---------------------------------------------------------------------------


def save_splatmaps(
    splatmaps: list[np.ndarray],
    output_dir: Path,
    prefix: str = "splatmap",
) -> list[Path]:
    """Save each splatmap layer as an 8-bit grayscale PNG.

    Filenames follow the pattern ``{prefix}_layer{i}.png``.

    Returns the list of paths written.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    paths: list[Path] = []
    for i, layer in enumerate(splatmaps):
        data_u8 = (np.clip(layer, 0.0, 1.0) * 255).astype(np.uint8)
        img = Image.fromarray(data_u8, mode="L")
        p = output_dir / f"{prefix}_layer{i}.png"
        img.save(str(p))
        paths.append(p)

    return paths


# ---------------------------------------------------------------------------
# RGBA packing (4 layers per texture for UE)
# ---------------------------------------------------------------------------


def pack_splatmaps_rgba(splatmaps: list[np.ndarray]) -> list[np.ndarray]:
    """Pack splatmap layers into RGBA textures (4 layers per texture).

    Unreal can sample four material weights from a single RGBA texture.
    This function groups the input layers into batches of four and writes
    each batch into the R, G, B, A channels of a ``uint8`` array.

    If the last group has fewer than 4 layers the remaining channels are
    filled with zeros.

    Returns
    -------
    list[np.ndarray]
        Each element is a ``(H, W, 4)`` uint8 array.
    """
    if not splatmaps:
        return []

    H, W = splatmaps[0].shape
    num_groups = math.ceil(len(splatmaps) / 4)

    packed: list[np.ndarray] = []
    for g in range(num_groups):
        rgba = np.zeros((H, W, 4), dtype=np.uint8)
        for ch in range(4):
            idx = g * 4 + ch
            if idx < len(splatmaps):
                rgba[:, :, ch] = (np.clip(splatmaps[idx], 0.0, 1.0) * 255).astype(
                    np.uint8
                )
        packed.append(rgba)

    return packed
