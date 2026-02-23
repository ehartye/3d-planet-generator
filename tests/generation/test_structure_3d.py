import pytest
from unittest.mock import AsyncMock
from pathlib import Path

from planetgen.generation.structure_3d import (
    Structure3DRequest,
    Structure3DGenerator,
)
from planetgen.generation.backends.base import GenerationResult


def test_structure_3d_request_defaults():
    req = Structure3DRequest(
        image_path="/tmp/structure_concept.png",
        structure_type="obsidian_obelisk",
    )
    assert req.image_path == "/tmp/structure_concept.png"
    assert req.structure_type == "obsidian_obelisk"
    assert req.target_poly_count == 15000
    assert req.grid_size == 2.0
    assert req.output_format == "glb"


def test_register_backend():
    gen = Structure3DGenerator()
    mock_backend = AsyncMock()
    gen.register_backend("local", mock_backend)
    assert "local" in gen._backends
    assert gen._backends["local"] is mock_backend


@pytest.mark.asyncio
async def test_generate_from_concept_primary_success():
    mock_backend = AsyncMock()
    mock_backend.generate.return_value = GenerationResult(
        mesh_path="/tmp/structure.glb",
        texture_paths=["/tmp/structure_albedo.png"],
        poly_count=14000,
        success=True,
    )

    gen = Structure3DGenerator()
    gen.register_backend("local", mock_backend)

    result = await gen.generate_from_concept(
        image_path=Path("/tmp/concept.png"),
        structure_type="obsidian_obelisk",
        target_poly_count=15000,
        backend="local",
    )

    assert result.success is True
    assert result.mesh_path == "/tmp/structure.glb"
    assert result.poly_count == 14000
    mock_backend.generate.assert_called_once()

    # Verify the GenerationRequest passed to the backend
    call_args = mock_backend.generate.call_args[0][0]
    assert call_args.asset_category == "structure"
    assert call_args.target_poly_count == 15000
    assert call_args.concept_image_path == str(Path("/tmp/concept.png"))


@pytest.mark.asyncio
async def test_generate_from_concept_fallback():
    # Primary backend fails
    mock_primary = AsyncMock()
    mock_primary.generate.return_value = GenerationResult(
        success=False, error="GPU out of memory"
    )

    # Fallback backend succeeds
    mock_fallback = AsyncMock()
    mock_fallback.generate.return_value = GenerationResult(
        mesh_path="/tmp/structure_fallback.glb",
        texture_paths=[],
        poly_count=12000,
        success=True,
    )

    gen = Structure3DGenerator()
    gen.register_backend("local", mock_primary)
    gen.register_backend("cloud", mock_fallback)

    result = await gen.generate_from_concept(
        image_path=Path("/tmp/concept.png"),
        structure_type="lava_altar",
        target_poly_count=15000,
        backend="local",
        fallback_backend="cloud",
    )

    assert result.success is True
    assert result.poly_count == 12000
    assert result.mesh_path == "/tmp/structure_fallback.glb"
    mock_primary.generate.assert_called_once()
    mock_fallback.generate.assert_called_once()


@pytest.mark.asyncio
async def test_generate_from_concept_no_backend():
    gen = Structure3DGenerator()

    result = await gen.generate_from_concept(
        image_path=Path("/tmp/concept.png"),
        structure_type="ice_monolith",
    )

    assert result.success is False
    assert result.error != ""


def test_estimate_poly_budget_small():
    gen = Structure3DGenerator()
    # All dimensions < 3m
    budget = gen.estimate_poly_budget((2.0, 2.0, 2.5))
    assert budget == 8000


def test_estimate_poly_budget_medium():
    gen = Structure3DGenerator()
    # Max dimension between 3 and 6 (inclusive)
    budget = gen.estimate_poly_budget((4.0, 4.0, 5.0))
    assert budget == 15000


def test_estimate_poly_budget_large():
    gen = Structure3DGenerator()
    # Max dimension > 6m
    budget = gen.estimate_poly_budget((8.0, 8.0, 3.0))
    assert budget == 20000
