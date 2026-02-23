from planetgen.config import load_config, load_asset_budgets


def test_load_config_returns_generation_section():
    cfg = load_config()
    assert cfg.generation.max_retries == 2
    assert cfg.generation.clip_threshold_approve == 0.75


def test_load_config_returns_backend_urls():
    cfg = load_config()
    assert "localhost" in cfg.backends.local.comfyui_url
    assert "tripo" in cfg.backends.cloud.tripo_api_url


def test_load_asset_budgets():
    budgets = load_asset_budgets()
    assert budgets.poly_budgets["mineral"].lod0 == 2000
    assert budgets.texture_budgets["fauna"] == 2048
    assert budgets.bounding_boxes["scatter"] == [1, 1, 1]
