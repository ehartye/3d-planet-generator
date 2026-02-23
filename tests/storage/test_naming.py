from planetgen.storage.naming import asset_name, texture_name, validate_name


def test_asset_name():
    name = asset_name("volcanic_badlands", "mineral", "Obsidian_Cluster", "A")
    assert name == "SM_VolcanicBadlands_Mineral_ObsidianCluster_A"


def test_texture_name():
    name = texture_name("VolcanicBadlands_Mineral_ObsidianCluster_A", "Albedo", 1024)
    assert name == "T_VolcanicBadlands_Mineral_ObsidianCluster_A_Albedo_1K"


def test_validate_name_valid():
    assert validate_name("SM_VolcanicBadlands_Mineral_ObsidianCluster_A") is True


def test_validate_name_invalid():
    assert validate_name("obsidian rock thing") is False
