import json
from planetgen.storage.planet_store import PlanetStore
from planetgen.spec.schema import PlanetSpec, BiomeSpec


def test_create_planet_directory(tmp_path):
    store = PlanetStore(base_dir=tmp_path)
    spec = PlanetSpec(
        seed=42, planet_class="test",
        biomes=[BiomeSpec(type="test_biome", coverage=1.0, elevation="low")],
    )
    planet_dir = store.create_planet(spec)
    assert (planet_dir / "spec.json").exists()
    assert (planet_dir / "terrain").is_dir()
    assert (planet_dir / "assets" / "minerals").is_dir()
    assert (planet_dir / "previews").is_dir()


def test_save_and_load_spec(tmp_path):
    store = PlanetStore(base_dir=tmp_path)
    spec = PlanetSpec(
        seed=42, planet_class="volcanic",
        biomes=[BiomeSpec(type="lava", coverage=1.0, elevation="high")],
    )
    store.create_planet(spec)
    loaded = store.load_spec(42)
    assert loaded.seed == 42
    assert loaded.planet_class == "volcanic"


def test_list_planets(tmp_path):
    store = PlanetStore(base_dir=tmp_path)
    for seed in [10, 20, 30]:
        spec = PlanetSpec(
            seed=seed, planet_class="test",
            biomes=[BiomeSpec(type="t", coverage=1.0, elevation="low")],
        )
        store.create_planet(spec)
    planets = store.list_planets()
    assert set(planets) == {10, 20, 30}
