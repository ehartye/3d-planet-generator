import pytest
from unittest.mock import AsyncMock, patch
from planetgen.generation.router import GenerationRouter
from planetgen.generation.backends.base import GenerationRequest, GenerationResult


def test_generation_request_creation():
    req = GenerationRequest(
        prompt="Jagged obsidian formation with glowing orange veins",
        asset_category="mineral",
        target_poly_count=2000,
        output_format="fbx",
    )
    assert req.asset_category == "mineral"
    assert req.target_poly_count == 2000


@pytest.mark.asyncio
async def test_router_selects_backend_from_config():
    router = GenerationRouter()
    req = GenerationRequest(
        prompt="test rock",
        asset_category="mineral",
    )
    backend_name = router.select_backend(req)
    assert backend_name in ("local", "cloud")


@pytest.mark.asyncio
async def test_router_generate_returns_result():
    mock_backend = AsyncMock()
    mock_backend.generate.return_value = GenerationResult(
        mesh_path="/tmp/test.fbx",
        texture_paths=["/tmp/test_albedo.png"],
        poly_count=1500,
        success=True,
    )

    router = GenerationRouter()
    router._backends["cloud"] = mock_backend

    req = GenerationRequest(prompt="test rock", asset_category="mineral")
    result = await router.generate(req, backend_override="cloud")
    assert result.success is True
    assert result.poly_count == 1500
