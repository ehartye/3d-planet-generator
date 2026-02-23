import pytest
from planetgen.generation.structures import (
    StructureDecomposer,
    StructureTask,
    _match_biome_category,
)
from planetgen.spec.schema import PlanetSpec, BiomeSpec


# ---------------------------------------------------------------------------
# StructureTask unit tests
# ---------------------------------------------------------------------------


def test_structure_task_asset_id():
    task = StructureTask(
        biome="volcanic",
        structure_type="obsidian_obelisk",
        variant="A",
        planet_seed=42,
        traits=["tall dark spire", "carved runes"],
        size_meters=(2, 2, 6),
    )
    assert task.asset_id == "SM_Volcanic_Structure_ObsidianObelisk_A"


def test_structure_task_build_prompt():
    task = StructureTask(
        biome="frozen_tundra",
        structure_type="ice_monolith",
        variant="B",
        planet_seed=7,
        traits=["massive ice block", "frozen runes", "blue glow"],
        size_meters=(3, 3, 8),
    )
    prompt = task.build_prompt()
    assert "ice monolith" in prompt
    assert "frozen tundra" in prompt
    assert "massive ice block" in prompt
    assert "3x3x8" in prompt


# ---------------------------------------------------------------------------
# _match_biome_category tests
# ---------------------------------------------------------------------------


def test_match_biome_category_direct():
    """A biome type containing a category key should match directly."""
    assert _match_biome_category("volcanic_badlands") == "volcanic"


def test_match_biome_category_alias():
    """A biome type containing a known alias keyword should resolve."""
    assert _match_biome_category("lava_fields") == "volcanic"


def test_match_biome_category_unknown():
    """A biome type with no matching category or alias should return None."""
    assert _match_biome_category("alien_wasteland") is None


# ---------------------------------------------------------------------------
# StructureDecomposer tests
# ---------------------------------------------------------------------------


@pytest.fixture
def single_volcanic_spec():
    return PlanetSpec(
        seed=42,
        planet_class="volcanic",
        biomes=[
            BiomeSpec(type="volcanic_badlands", coverage=1.0, elevation="high"),
        ],
    )


@pytest.fixture
def unknown_biome_spec():
    return PlanetSpec(
        seed=99,
        planet_class="alien",
        biomes=[
            BiomeSpec(type="alien_wasteland", coverage=1.0, elevation="low"),
        ],
    )


@pytest.fixture
def mixed_coverage_spec():
    return PlanetSpec(
        seed=55,
        planet_class="mixed",
        biomes=[
            BiomeSpec(type="volcanic_badlands", coverage=0.9, elevation="high"),
            BiomeSpec(type="frozen_tundra", coverage=0.1, elevation="low"),
        ],
    )


def test_decompose_single_biome(single_volcanic_spec):
    """Single volcanic biome should produce tasks for all volcanic structure defs."""
    decomposer = StructureDecomposer()
    tasks = decomposer.decompose(single_volcanic_spec)

    assert len(tasks) > 0
    assert all(isinstance(t, StructureTask) for t in tasks)

    # All tasks should be for the volcanic biome
    assert all(t.biome == "volcanic_badlands" for t in tasks)

    # Should include the known volcanic structure types
    structure_types = {t.structure_type for t in tasks}
    assert "obsidian_obelisk" in structure_types
    assert "lava_altar" in structure_types
    assert "basalt_arch" in structure_types


def test_decompose_unknown_biome_uses_default(unknown_biome_spec):
    """Unrecognised biome types should fall back to the default ancient_ruin."""
    decomposer = StructureDecomposer()
    tasks = decomposer.decompose(unknown_biome_spec)

    assert len(tasks) > 0
    structure_types = {t.structure_type for t in tasks}
    assert "ancient_ruin" in structure_types


def test_decompose_variant_count_scales_with_coverage(mixed_coverage_spec):
    """Biomes with higher coverage should generate more variants per structure."""
    decomposer = StructureDecomposer()
    tasks = decomposer.decompose(mixed_coverage_spec)

    volcanic_tasks = [t for t in tasks if t.biome == "volcanic_badlands"]
    frozen_tasks = [t for t in tasks if t.biome == "frozen_tundra"]

    # High-coverage volcanic biome (0.9) should have more total tasks
    # than low-coverage frozen biome (0.1)
    assert len(volcanic_tasks) > len(frozen_tasks)

    # Volcanic (0.9 * 3 = 2.7 -> 2 variants per structure, capped at 2)
    # Check that at least some structure types have 2 variants
    from collections import Counter
    volcanic_type_counts = Counter(t.structure_type for t in volcanic_tasks)
    assert any(count == 2 for count in volcanic_type_counts.values())

    # Frozen (0.1 * 3 = 0.3 -> 1 variant per structure)
    frozen_type_counts = Counter(t.structure_type for t in frozen_tasks)
    assert all(count == 1 for count in frozen_type_counts.values())
