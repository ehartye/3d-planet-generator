import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from planetgen.generation.minerals import MineralGenerator, MineralTask
from planetgen.spec.schema import PlanetSpec, BiomeSpec
from planetgen.generation.backends.base import GenerationResult


@pytest.fixture
def sample_spec():
    return PlanetSpec(
        seed=42,
        planet_class="volcanic",
        biomes=[
            BiomeSpec(type="lava_fields", coverage=0.6, elevation="high"),
            BiomeSpec(type="obsidian_flats", coverage=0.4, elevation="low"),
        ],
        mineral_profile=["sulfur", "obsidian", "volcanic_glass"],
    )


def test_decompose_mineral_tasks(sample_spec):
    gen = MineralGenerator()
    tasks = gen.decompose(sample_spec)
    assert len(tasks) > 0
    assert all(isinstance(t, MineralTask) for t in tasks)
    # Should have tasks for each mineral in each biome
    assert any(t.mineral_type == "obsidian" for t in tasks)


def test_mineral_task_builds_prompt():
    task = MineralTask(
        biome="volcanic_badlands",
        mineral_type="obsidian",
        variant="A",
        planet_seed=42,
    )
    prompt = task.build_prompt()
    assert "obsidian" in prompt.lower()
    assert "volcanic" in prompt.lower()


@pytest.mark.asyncio
async def test_generate_single_mineral():
    gen = MineralGenerator()
    task = MineralTask(
        biome="volcanic_badlands",
        mineral_type="obsidian",
        variant="A",
        planet_seed=42,
    )

    mock_router = AsyncMock()
    mock_router.generate.return_value = GenerationResult(
        mesh_path="/tmp/obsidian.fbx",
        texture_paths=["/tmp/obsidian_albedo.png"],
        poly_count=1500,
        success=True,
    )

    result = await gen.generate_one(task, router=mock_router)
    assert result.success is True
    mock_router.generate.assert_called_once()
