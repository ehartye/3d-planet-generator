import pytest
from unittest.mock import AsyncMock, patch
from pathlib import Path
from planetgen.textures.pbr_extractor import (
    PBRExtractor,
    PBRMapSet,
    build_chord_workflow,
)
from planetgen.textures.comfyui_client import WorkflowResult


def test_pbr_map_set_creation():
    maps = PBRMapSet(
        albedo="/textures/albedo.png",
        normal="/textures/normal.png",
        roughness="/textures/roughness.png",
    )
    assert maps.albedo == "/textures/albedo.png"
    assert maps.metallic is None


def test_pbr_map_set_required_maps():
    maps = PBRMapSet(
        albedo="a.png",
        normal="n.png",
        roughness="r.png",
    )
    present = maps.present_maps()
    assert "albedo" in present
    assert "normal" in present
    assert "roughness" in present
    assert "metallic" not in present


def test_build_chord_workflow():
    workflow = build_chord_workflow(
        input_image_path="/path/to/albedo.png",
    )
    assert isinstance(workflow, dict)
    assert len(workflow) > 0


@pytest.mark.asyncio
async def test_extract_pbr_maps():
    mock_client = AsyncMock()
    mock_client.run_workflow.return_value = WorkflowResult(
        prompt_id="pbr-123",
        images={
            "normal_save": ["/tmp/normal_00001_.png"],
            "roughness_save": ["/tmp/roughness_00001_.png"],
            "metallic_save": ["/tmp/metallic_00001_.png"],
            "ao_save": ["/tmp/ao_00001_.png"],
        },
        success=True,
    )

    extractor = PBRExtractor(client=mock_client)
    result = await extractor.extract(
        albedo_path=Path("/tmp/textures/albedo.png"),
        output_dir=Path("/tmp/pbr_output"),
    )

    assert isinstance(result, PBRMapSet)
    assert result.albedo is not None
    assert result.normal is not None
    mock_client.run_workflow.assert_called_once()
