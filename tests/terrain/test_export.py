from pathlib import Path
import numpy as np
from PIL import Image
from planetgen.terrain.export import save_heightmap, save_biome_map


def test_save_heightmap_creates_16bit_png(tmp_path):
    hmap = np.random.rand(128, 128).astype(np.float32)
    out = tmp_path / "heightmap.png"
    save_heightmap(hmap, out)
    assert out.exists()
    img = Image.open(out)
    assert img.mode == "I;16"
    assert img.size == (128, 128)


def test_save_biome_map_creates_indexed_png(tmp_path):
    bmap = np.random.randint(0, 17, (64, 64), dtype=np.int32)
    out = tmp_path / "biome_map.png"
    save_biome_map(bmap, out)
    assert out.exists()
    img = Image.open(out)
    assert img.size == (64, 64)
