import pytest
from unittest.mock import AsyncMock, patch
from pathlib import Path
from planetgen.textures.tiling_generator import (
    TilingTextureGenerator,
    TextureRequest,
    build_flux_tiling_workflow,
)
from planetgen.textures.comfyui_client import WorkflowResult


def test_texture_request_creation():
    req = TextureRequest(
        biome_type="volcanic_badlands",
        texture_type="ground",
        resolution=1024,
        seed=42,
    )
    assert req.biome_type == "volcanic_badlands"
    assert req.resolution == 1024


def test_texture_request_builds_prompt():
    req = TextureRequest(
        biome_type="volcanic_badlands",
        texture_type="ground",
        resolution=1024,
        seed=42,
    )
    prompt = req.build_prompt()
    assert "volcanic" in prompt.lower()
    assert "ground" in prompt.lower()
    assert "seamless" in prompt.lower() or "tiling" in prompt.lower()


def test_build_flux_tiling_workflow():
    workflow = build_flux_tiling_workflow(
        prompt="Seamless volcanic ground texture",
        resolution=1024,
        seed=42,
    )
    assert isinstance(workflow, dict)
    # Should have nodes for the model loader, sampler, etc
    assert len(workflow) > 0


@pytest.mark.asyncio
async def test_generate_texture():
    mock_client = AsyncMock()
    mock_client.run_workflow.return_value = WorkflowResult(
        prompt_id="tex-123",
        images={"save_image": ["/tmp/texture_00001_.png"]},
        success=True,
    )

    gen = TilingTextureGenerator(client=mock_client)
    req = TextureRequest(
        biome_type="frozen_tundra",
        texture_type="snow_ground",
        resolution=1024,
        seed=42,
    )

    result = await gen.generate(req, output_dir=Path("/tmp/textures"))
    assert result.success is True
    mock_client.run_workflow.assert_called_once()
