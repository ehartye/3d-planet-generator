import pytest
from planetgen.generation.fauna import (
    FaunaDecomposer,
    FaunaTask,
    _match_biome_category,
    _select_size,
    SIZE_DISTRIBUTION,
    NICHE_NAME_SUFFIXES,
)
from planetgen.spec.schema import PlanetSpec, BiomeSpec


# ---------------------------------------------------------------------------
# FaunaTask unit tests
# ---------------------------------------------------------------------------


def test_fauna_task_asset_id():
    """FaunaTask.asset_id follows SM_Biome_Fauna_Name_Variant convention."""
    task = FaunaTask(
        biome="volcanic",
        species_name="Magma Stalker",
        ecological_niche="predator",
        size_category="large",
        variant="A",
        planet_seed=42,
        hostility="high",
        archetype={"name_prefix": "Magma", "traits": ["heat-resistant"]},
    )
    assert task.asset_id == "SM_Volcanic_Fauna_MagmaStalker_A"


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
# _select_size tests
# ---------------------------------------------------------------------------


def test_select_size_predator():
    """Predator niche should return 'medium' or 'large'."""
    sizes = SIZE_DISTRIBUTION["predator"]
    for i in range(len(sizes)):
        result = _select_size("predator", i)
        assert result in ("medium", "large")


def test_select_size_ambient():
    """Ambient niche should return 'tiny' or 'small'."""
    sizes = SIZE_DISTRIBUTION["ambient"]
    for i in range(len(sizes)):
        result = _select_size("ambient", i)
        assert result in ("tiny", "small")


def test_select_size_unknown_niche():
    """Unknown niche should fall back to 'medium'."""
    assert _select_size("nonexistent_niche", 0) == "medium"


# ---------------------------------------------------------------------------
# FaunaDecomposer tests
# ---------------------------------------------------------------------------


@pytest.fixture
def two_biome_spec():
    return PlanetSpec(
        seed=42,
        planet_class="test",
        biomes=[
            BiomeSpec(type="volcanic_badlands", coverage=0.7),
            BiomeSpec(type="frozen_tundra", coverage=0.3),
        ],
        fauna_hostility="high",
        fauna_count=8,
    )


def test_decompose_respects_fauna_count(two_biome_spec):
    """PlanetSpec with fauna_count=8 produces no more than 8 tasks."""
    tasks = FaunaDecomposer().decompose(two_biome_spec)
    assert len(tasks) <= two_biome_spec.fauna_count
    # Should be close to fauna_count (at least 6 given rounding)
    assert len(tasks) >= two_biome_spec.fauna_count - 2


def test_decompose_distributes_by_coverage(two_biome_spec):
    """Biome with 0.7 coverage gets more creatures than 0.3."""
    tasks = FaunaDecomposer().decompose(two_biome_spec)
    volcanic_tasks = [t for t in tasks if "volcanic" in t.biome]
    frozen_tasks = [t for t in tasks if "frozen" in t.biome or "tundra" in t.biome]
    assert len(volcanic_tasks) > len(frozen_tasks)


def test_decompose_unknown_biome_uses_default():
    """Unknown biome type still produces tasks with 'Alien' prefix."""
    spec = PlanetSpec(
        seed=99,
        planet_class="alien",
        biomes=[
            BiomeSpec(type="alien_wasteland", coverage=1.0),
        ],
        fauna_hostility="low",
        fauna_count=4,
    )
    tasks = FaunaDecomposer().decompose(spec)
    assert len(tasks) > 0
    assert all(isinstance(t, FaunaTask) for t in tasks)
    # All tasks should use the default "Alien" prefix in species_name
    assert all("Alien" in t.species_name for t in tasks)


def test_decompose_assigns_niches_by_hostility():
    """High hostility produces more predator-class niches."""
    spec = PlanetSpec(
        seed=42,
        planet_class="test",
        biomes=[
            BiomeSpec(type="volcanic_badlands", coverage=0.7),
            BiomeSpec(type="frozen_tundra", coverage=0.3),
        ],
        fauna_hostility="high",
        fauna_count=8,
    )
    tasks = FaunaDecomposer().decompose(spec)
    predator_count = sum(
        1 for t in tasks if t.ecological_niche in ("predator", "apex_predator")
    )
    # High hostility pool is ["apex_predator", "predator", "predator", "scavenger"]
    # so at least half should be predator-class
    assert predator_count >= len(tasks) // 2


def test_decompose_all_tasks_have_valid_fields(two_biome_spec):
    """Every task returned by decompose should have populated fields."""
    tasks = FaunaDecomposer().decompose(two_biome_spec)
    for task in tasks:
        assert task.biome
        assert task.species_name
        assert task.ecological_niche
        assert task.size_category
        assert task.variant == "A"
        assert task.planet_seed == 42
        assert task.hostility == "high"


def test_decompose_zero_fauna_count():
    """fauna_count=0 should produce no tasks."""
    spec = PlanetSpec(
        seed=1,
        planet_class="test",
        biomes=[BiomeSpec(type="volcanic_badlands", coverage=1.0)],
        fauna_hostility="low",
        fauna_count=0,
    )
    tasks = FaunaDecomposer().decompose(spec)
    assert len(tasks) == 0
