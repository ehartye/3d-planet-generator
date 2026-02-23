import pytest
from unittest.mock import AsyncMock, patch
from planetgen.generation.flora import (
    FloraDecomposer,
    FloraTask,
    FloraGenerationPath,
)
from planetgen.spec.schema import PlanetSpec, BiomeSpec


@pytest.fixture
def volcanic_spec():
    return PlanetSpec(
        seed=42,
        planet_class="volcanic",
        biomes=[
            BiomeSpec(type="lava_fields", coverage=0.6, elevation="high"),
            BiomeSpec(type="ash_wastes", coverage=0.4, elevation="mid"),
        ],
        flora_density="dense",
    )


@pytest.fixture
def sparse_spec():
    return PlanetSpec(
        seed=99,
        planet_class="barren",
        biomes=[
            BiomeSpec(type="dust_plains", coverage=1.0, elevation="low"),
        ],
        flora_density="sparse",
    )


def test_flora_task_creation():
    task = FloraTask(
        biome="lava_fields",
        flora_type="fire_fern",
        variant="A",
        planet_seed=42,
        path=FloraGenerationPath.LSYSTEM,
        traits=["heat resistant", "red fronds"],
        height_meters=1.5,
    )
    assert task.biome == "lava_fields"
    assert task.path == FloraGenerationPath.LSYSTEM


def test_decompose_produces_tasks(volcanic_spec):
    decomposer = FloraDecomposer()
    tasks = decomposer.decompose(volcanic_spec)
    assert len(tasks) > 0
    assert all(isinstance(t, FloraTask) for t in tasks)


def test_decompose_routes_by_complexity(volcanic_spec):
    decomposer = FloraDecomposer()
    tasks = decomposer.decompose(volcanic_spec)

    simple_tasks = [t for t in tasks if t.path == FloraGenerationPath.LSYSTEM]
    complex_tasks = [t for t in tasks if t.path == FloraGenerationPath.AI_3D]

    # Should have both simple and complex flora
    assert len(simple_tasks) > 0
    assert len(complex_tasks) > 0


def test_decompose_density_affects_count(volcanic_spec, sparse_spec):
    decomposer = FloraDecomposer()
    dense_tasks = decomposer.decompose(volcanic_spec)
    sparse_tasks = decomposer.decompose(sparse_spec)

    # Dense should produce more tasks than sparse
    assert len(dense_tasks) > len(sparse_tasks)


def test_flora_task_has_asset_name():
    task = FloraTask(
        biome="crystal_fields",
        flora_type="crystal_cactus",
        variant="A",
        planet_seed=42,
        path=FloraGenerationPath.AI_3D,
    )
    assert "SM_" in task.asset_id
    assert "Flora" in task.asset_id


def test_decompose_generates_variants(volcanic_spec):
    decomposer = FloraDecomposer()
    tasks = decomposer.decompose(volcanic_spec)

    # Group by flora type — should have multiple variants
    from collections import Counter
    type_counts = Counter(t.flora_type for t in tasks)
    assert any(count >= 2 for count in type_counts.values())
