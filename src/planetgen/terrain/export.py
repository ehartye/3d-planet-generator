from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


def save_heightmap(heightmap: np.ndarray, path: Path) -> None:
    """Save heightmap as 16-bit grayscale PNG (Unreal Landscape format)."""
    # Scale [0,1] float to [0, 65535] uint16
    data_16 = (np.clip(heightmap, 0.0, 1.0) * 65535).astype(np.uint16)
    img = Image.fromarray(data_16, mode="I;16")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def save_biome_map(biome_map: np.ndarray, path: Path) -> None:
    """Save biome ID map as 8-bit indexed PNG."""
    data_8 = np.clip(biome_map, 0, 255).astype(np.uint8)
    img = Image.fromarray(data_8, mode="L")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
