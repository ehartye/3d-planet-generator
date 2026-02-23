import pytest
from unittest.mock import AsyncMock
from pathlib import Path

from planetgen.generation.fauna_3d import (
    Fauna3DRequest,
    Fauna3DGenerator,
    SIZE_POLY_BUDGETS,
)
from planetgen.generation.backends.base import GenerationResult


# ---- Fauna3DRequest dataclass ------------------------------------------------

def test_fauna_3d_request_defaults():
    """Fauna3DRequest has correct defaults for poly count and format."""
    req = Fauna3DRequest(
        image_path="/tmp/fauna_concept.png",
        species_name="Lava Stalker",
        size_category="medium",
    )
    assert req.image_path == "/tmp/fauna_concept.png"
    assert req.species_name == "Lava Stalker"
    assert req.size_category == "medium"
    assert req.target_poly_count == 10000
    assert req.output_format == "glb"


# ---- SIZE_POLY_BUDGETS dict -------------------------------------------------

def test_size_poly_budgets_all_sizes():
    """SIZE_POLY_BUDGETS contains all 5 size categories with correct values."""
    assert len(SIZE_POLY_BUDGETS) == 5
    assert "tiny" in SIZE_POLY_BUDGETS
    assert "small" in SIZE_POLY_BUDGETS
    assert "medium" in SIZE_POLY_BUDGETS
    assert "large" in SIZE_POLY_BUDGETS
    assert "massive" in SIZE_POLY_BUDGETS
    assert SIZE_POLY_BUDGETS["tiny"] == 3000
    assert SIZE_POLY_BUDGETS["small"] == 5000
    assert SIZE_POLY_BUDGETS["medium"] == 10000
    assert SIZE_POLY_BUDGETS["large"] == 15000
    assert SIZE_POLY_BUDGETS["massive"] == 20000


# ---- get_poly_budget ---------------------------------------------------------

def test_get_poly_budget_medium():
    """'medium' size category returns 10000."""
    gen = Fauna3DGenerator()
    assert gen.get_poly_budget("medium") == 10000


def test_get_poly_budget_massive():
    """'massive' size category returns 20000."""
    gen = Fauna3DGenerator()
    assert gen.get_poly_budget("massive") == 20000


def test_get_poly_budget_unknown_defaults():
    """Unknown size category falls back to 10000."""
    gen = Fauna3DGenerator()
    assert gen.get_poly_budget("gargantuan") == 10000


# ---- generate_from_concept ---------------------------------------------------

@pytest.mark.asyncio
async def test_generate_from_concept_success():
    """Primary backend succeeds, result returned with asset_category='fauna'."""
    mock_backend = AsyncMock()
    mock_backend.generate = AsyncMock(return_value=GenerationResult(
        mesh_path="/out/mesh.glb", poly_count=10000, success=True
    ))
    gen = Fauna3DGenerator()
    gen.register_backend("cloud", mock_backend)

    result = await gen.generate_from_concept(
        Path("/tmp/concept.png"), "Test Beast", "medium"
    )
    assert result.success
    assert result.mesh_path == "/out/mesh.glb"
    assert result.poly_count == 10000
    mock_backend.generate.assert_called_once()

    # Verify the request had asset_category="fauna"
    call_args = mock_backend.generate.call_args[0][0]
    assert call_args.asset_category == "fauna"
    assert call_args.target_poly_count == 10000
    assert call_args.concept_image_path == str(Path("/tmp/concept.png"))


@pytest.mark.asyncio
async def test_generate_from_concept_fallback():
    """Primary backend fails, fallback backend succeeds."""
    mock_primary = AsyncMock()
    mock_primary.generate = AsyncMock(return_value=GenerationResult(
        success=False, error="Tripo API timeout"
    ))

    mock_fallback = AsyncMock()
    mock_fallback.generate = AsyncMock(return_value=GenerationResult(
        mesh_path="/out/fallback.glb", poly_count=9000, success=True
    ))

    gen = Fauna3DGenerator()
    gen.register_backend("cloud", mock_primary)
    gen.register_backend("local", mock_fallback)

    result = await gen.generate_from_concept(
        Path("/tmp/concept.png"), "Lava Stalker", "large",
        backend="cloud", fallback_backend="local",
    )

    assert result.success
    assert result.mesh_path == "/out/fallback.glb"
    assert result.poly_count == 9000
    mock_primary.generate.assert_called_once()
    mock_fallback.generate.assert_called_once()


# ---- generate_with_retries ---------------------------------------------------

@pytest.mark.asyncio
async def test_generate_with_retries_first_try_success():
    """First attempt succeeds, generate_from_concept called only once."""
    mock_backend = AsyncMock()
    mock_backend.generate = AsyncMock(return_value=GenerationResult(
        mesh_path="/out/mesh.glb", poly_count=10000, success=True
    ))

    gen = Fauna3DGenerator()
    gen.register_backend("cloud", mock_backend)

    result = await gen.generate_with_retries(
        Path("/tmp/concept.png"), "Test Beast", "medium", max_retries=2,
    )

    assert result.success
    assert mock_backend.generate.call_count == 1


@pytest.mark.asyncio
async def test_generate_with_retries_eventual_success():
    """First attempt fails, second succeeds."""
    fail_result = GenerationResult(success=False, error="transient error")
    success_result = GenerationResult(
        mesh_path="/out/mesh.glb", poly_count=10000, success=True
    )

    mock_backend = AsyncMock()
    mock_backend.generate = AsyncMock(side_effect=[fail_result, success_result])

    gen = Fauna3DGenerator()
    gen.register_backend("cloud", mock_backend)

    result = await gen.generate_with_retries(
        Path("/tmp/concept.png"), "Test Beast", "medium",
        backend="cloud", fallback_backend=None, max_retries=2,
    )

    assert result.success
    assert result.mesh_path == "/out/mesh.glb"
    assert mock_backend.generate.call_count == 2


@pytest.mark.asyncio
async def test_generate_with_retries_all_fail():
    """All attempts fail, last error result returned."""
    fail1 = GenerationResult(success=False, error="error 1")
    fail2 = GenerationResult(success=False, error="error 2")
    fail3 = GenerationResult(success=False, error="error 3")

    mock_backend = AsyncMock()
    mock_backend.generate = AsyncMock(side_effect=[fail1, fail2, fail3])

    gen = Fauna3DGenerator()
    gen.register_backend("cloud", mock_backend)

    result = await gen.generate_with_retries(
        Path("/tmp/concept.png"), "Test Beast", "medium",
        backend="cloud", fallback_backend=None, max_retries=2,
    )

    assert not result.success
    assert result.error == "error 3"
    # max_retries=2 means 1 initial + 2 retries = 3 total attempts
    assert mock_backend.generate.call_count == 3
