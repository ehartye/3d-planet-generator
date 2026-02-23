import pytest
from unittest.mock import AsyncMock
from pathlib import Path
from planetgen.generation.structure_concept import (
    StructureConcept,
    StructureConceptGenerator,
    build_structure_workflow,
    BIOME_STRUCTURE_TYPES,
)
from planetgen.textures.comfyui_client import WorkflowResult


def test_structure_concept_creation():
    concept = StructureConcept(
        biome="volcanic_badlands",
        structure_type="obsidian_obelisk",
        traits=["tall spire", "carved runes", "glowing cracks"],
        size_meters=(2, 2, 6),
    )
    assert concept.structure_type == "obsidian_obelisk"
    assert concept.size_meters == (2, 2, 6)


def test_structure_concept_builds_prompt():
    concept = StructureConcept(
        biome="crystal_fields",
        structure_type="crystal_shrine",
        traits=["geometric", "translucent walls", "floating crystals"],
        size_meters=(4, 4, 3),
    )
    prompt = concept.build_prompt()
    assert "crystal" in prompt.lower()
    assert "shrine" in prompt.lower()
    assert "isometric" in prompt.lower()


def test_build_structure_workflow():
    workflow = build_structure_workflow(
        prompt="Isometric alien ruin on white background",
        seed=42,
    )
    assert isinstance(workflow, dict)
    assert len(workflow) > 0


def test_biome_structure_types_populated():
    assert len(BIOME_STRUCTURE_TYPES) >= 5
    for category, types in BIOME_STRUCTURE_TYPES.items():
        assert len(types) >= 2
        assert all("type" in t for t in types)


@pytest.mark.asyncio
async def test_generate_structure_concept():
    mock_client = AsyncMock()
    mock_client.run_workflow.return_value = WorkflowResult(
        prompt_id="struct-123",
        images={"save_image": ["/tmp/structure_concept.png"]},
        success=True,
    )

    gen = StructureConceptGenerator(client=mock_client)
    concept = StructureConcept(
        biome="frozen_tundra",
        structure_type="ice_monolith",
        traits=["massive", "frozen over"],
        size_meters=(3, 3, 5),
    )

    result = await gen.generate(concept, output_dir=Path("/tmp"), seed=42)
    assert result.success is True
    mock_client.run_workflow.assert_called_once()
