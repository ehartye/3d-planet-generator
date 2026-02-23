from planetgen.spec.seed_generator import generate_spec_from_seed
from planetgen.spec.schema import PlanetSpec


def test_same_seed_produces_same_spec():
    spec1 = generate_spec_from_seed(42)
    spec2 = generate_spec_from_seed(42)
    assert spec1.model_dump() == spec2.model_dump()


def test_different_seeds_produce_different_specs():
    spec1 = generate_spec_from_seed(42)
    spec2 = generate_spec_from_seed(43)
    assert spec1.planet_class != spec2.planet_class or spec1.biomes != spec2.biomes


def test_generated_spec_is_valid():
    spec = generate_spec_from_seed(12345)
    assert isinstance(spec, PlanetSpec)
    assert len(spec.biomes) >= 2
    assert len(spec.biomes) <= 5
    coverage = sum(b.coverage for b in spec.biomes)
    assert abs(coverage - 1.0) < 0.01


def test_generated_spec_has_minerals():
    spec = generate_spec_from_seed(99999)
    assert len(spec.mineral_profile) >= 2


def test_generated_spec_has_valid_palette():
    spec = generate_spec_from_seed(77777)
    p = spec.color_palette
    assert p.primary_hue_range[0] < p.primary_hue_range[1]
    assert 0 <= p.saturation_range[0] <= p.saturation_range[1] <= 1
