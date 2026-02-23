import pytest
from unittest.mock import AsyncMock, patch
from pathlib import Path
from planetgen.generation.flora_3d import (
    Flora3DGenerator,
    TrellisBackend,
    ImageToModelRequest,
)
from planetgen.generation.backends.base import GenerationResult


def test_image_to_model_request():
    req = ImageToModelRequest(
        image_path="/tmp/concept.png",
        asset_category="flora_complex",
        target_poly_count=8000,
    )
    assert req.image_path == "/tmp/concept.png"
    assert req.asset_category == "flora_complex"


def test_trellis_backend_creation():
    backend = TrellisBackend(model_name="microsoft/TRELLIS.2-4B")
    assert backend.model_name == "microsoft/TRELLIS.2-4B"


@pytest.mark.asyncio
async def test_trellis_health_check_without_gpu():
    backend = TrellisBackend()
    # Without actual GPU/model, health check should return False
    result = await backend.health_check()
    assert result is False


@pytest.mark.asyncio
async def test_flora_3d_generator_with_mock_backend():
    mock_backend = AsyncMock()
    mock_backend.generate.return_value = GenerationResult(
        mesh_path="/tmp/flora.glb",
        texture_paths=["/tmp/flora_albedo.png"],
        poly_count=7500,
        success=True,
    )

    gen = Flora3DGenerator()
    gen._backends["local"] = mock_backend

    result = await gen.generate_from_image(
        image_path=Path("/tmp/concept.png"),
        target_poly_count=8000,
        backend="local",
    )
    assert result.success is True
    assert result.poly_count == 7500


@pytest.mark.asyncio
async def test_flora_3d_generator_fallback():
    # Primary backend fails
    mock_primary = AsyncMock()
    mock_primary.generate.return_value = GenerationResult(
        success=False, error="GPU out of memory"
    )

    # Fallback backend succeeds
    mock_fallback = AsyncMock()
    mock_fallback.generate.return_value = GenerationResult(
        mesh_path="/tmp/flora_fallback.glb",
        poly_count=6000,
        success=True,
    )

    gen = Flora3DGenerator()
    gen._backends["local"] = mock_primary
    gen._backends["cloud"] = mock_fallback

    result = await gen.generate_from_image(
        image_path=Path("/tmp/concept.png"),
        target_poly_count=8000,
        backend="local",
        fallback_backend="cloud",
    )
    assert result.success is True
    assert result.poly_count == 6000
