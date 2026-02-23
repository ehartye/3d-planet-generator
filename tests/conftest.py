import pytest
from pathlib import Path


@pytest.fixture
def tmp_planet_dir(tmp_path):
    """Temporary directory structured like a planet output folder."""
    dirs = ["terrain", "assets/flora", "assets/fauna", "assets/minerals",
            "assets/structures", "assets/scatter", "materials/terrain",
            "previews", "unreal_import"]
    for d in dirs:
        (tmp_path / d).mkdir(parents=True)
    return tmp_path


@pytest.fixture
def sample_seed():
    return 8472910
