from __future__ import annotations

import numpy as np


def _simplex_octave(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    """Simple hash-based value noise as a pure-Python fallback.

    For production, replace with FastNoise2 bindings.
    """
    rng = np.random.RandomState(seed)
    # Generate a permutation table
    perm = rng.permutation(512).astype(np.int32)
    perm = np.concatenate([perm, perm])  # wrap-around

    xi = x.astype(np.int32)
    yi = y.astype(np.int32)
    xf = x - xi
    yf = y - yi

    # Smoothstep
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)

    # Hash corners
    aa = perm[perm[xi % 256] + yi % 256]
    ab = perm[perm[xi % 256] + (yi + 1) % 256]
    ba = perm[perm[(xi + 1) % 256] + yi % 256]
    bb = perm[perm[(xi + 1) % 256] + (yi + 1) % 256]

    # Convert hashes to gradients [-1, 1]
    g = lambda h: (h % 256) / 128.0 - 1.0

    # Bilinear interpolation
    x1 = g(aa) * (1 - u) + g(ba) * u
    x2 = g(ab) * (1 - u) + g(bb) * u
    return x1 * (1 - v) + x2 * v


def generate_heightmap(
    seed: int,
    width: int = 512,
    height: int = 512,
    roughness: float = 0.5,
    octaves: int = 6,
    lacunarity: float = 2.0,
    base_scale: float = 4.0,
) -> np.ndarray:
    """Generate a 2D heightmap using layered noise (fBm).

    Args:
        seed: Deterministic seed.
        width, height: Output dimensions.
        roughness: Controls how much fine detail appears (persistence/gain).
        octaves: Number of noise layers.
        lacunarity: Frequency multiplier per octave.
        base_scale: Initial frequency scale.

    Returns:
        float32 array of shape (height, width), values in [0, 1].
    """
    y_coords, x_coords = np.mgrid[0:height, 0:width].astype(np.float32)

    result = np.zeros((height, width), dtype=np.float32)
    amplitude = 1.0
    frequency = base_scale / width
    gain = 0.3 + roughness * 0.5  # roughness maps to 0.3-0.8 persistence

    for i in range(octaves):
        octave_seed = seed + i * 31
        noise = _simplex_octave(
            x_coords * frequency * width,
            y_coords * frequency * height,
            octave_seed,
        )
        result += noise * amplitude
        amplitude *= gain
        frequency *= lacunarity

    # Normalize to [0, 1]
    rmin, rmax = result.min(), result.max()
    if rmax - rmin > 0:
        result = (result - rmin) / (rmax - rmin)
    else:
        result = np.full_like(result, 0.5)

    return result
