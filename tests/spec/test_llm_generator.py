import json
import pytest
from unittest.mock import AsyncMock, patch
from planetgen.spec.llm_generator import generate_spec_from_description, build_prompt
from planetgen.spec.schema import PlanetSpec


def test_build_prompt_includes_description():
    prompt = build_prompt("A volcanic world with crystal spires")
    assert "volcanic" in prompt.lower()
    assert "crystal" in prompt.lower()
    assert "PlanetSpec" in prompt or "schema" in prompt.lower()


@pytest.mark.asyncio
async def test_generate_spec_from_description_parses_llm_response():
    mock_spec = {
        "seed": 1234,
        "planet_class": "volcanic",
        "biomes": [
            {"type": "lava_fields", "coverage": 0.6, "elevation": "low"},
            {"type": "crystal_fields", "coverage": 0.4, "elevation": "high"},
        ],
    }

    mock_client = AsyncMock()
    mock_client.messages.create.return_value = AsyncMock(
        content=[AsyncMock(text=json.dumps(mock_spec))]
    )

    with patch("planetgen.spec.llm_generator._get_client", return_value=mock_client):
        spec = await generate_spec_from_description(
            "A volcanic world with crystal spires", seed=1234
        )

    assert isinstance(spec, PlanetSpec)
    assert spec.seed == 1234
    assert spec.planet_class == "volcanic"
