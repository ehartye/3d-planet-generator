import pytest
from unittest.mock import AsyncMock
from pathlib import Path
from planetgen.generation.flora_concept import (
    FloraConcept,
    FloraConceptGenerator,
    build_concept_workflow,
)
from planetgen.textures.comfyui_client import WorkflowResult


def test_flora_concept_creation():
    concept = FloraConcept(
        biome="bioluminescent_jungle",
        plant_type="glowing_mushroom_tree",
        traits=["bioluminescent caps", "twisted trunk", "hanging tendrils"],
        height_meters=6.0,
    )
    assert concept.biome == "bioluminescent_jungle"
    assert len(concept.traits) == 3


def test_flora_concept_builds_prompt():
    concept = FloraConcept(
        biome="crystal_fields",
        plant_type="crystal_cactus",
        traits=["faceted surfaces", "translucent body", "glowing tips"],
        height_meters=2.0,
    )
    prompt = concept.build_prompt()
    assert "crystal" in prompt.lower()
    assert "cactus" in prompt.lower()
    assert "game" in prompt.lower() or "asset" in prompt.lower()


def test_build_concept_workflow():
    workflow = build_concept_workflow(
        prompt="A stylized alien mushroom tree on white background",
        seed=42,
        resolution=1024,
    )
    assert isinstance(workflow, dict)
    assert len(workflow) > 0


@pytest.mark.asyncio
async def test_generate_concept_art():
    mock_client = AsyncMock()
    mock_client.run_workflow.return_value = WorkflowResult(
        prompt_id="concept-123",
        images={"save_image": ["/tmp/concept_00001_.png"]},
        success=True,
    )

    gen = FloraConceptGenerator(client=mock_client)
    concept = FloraConcept(
        biome="volcanic_badlands",
        plant_type="fire_fern",
        traits=["heat resistant", "red fronds"],
        height_meters=1.5,
    )

    result = await gen.generate(concept, output_dir=Path("/tmp/concepts"), seed=42)
    assert result.success is True
    mock_client.run_workflow.assert_called_once()


@pytest.mark.asyncio
async def test_generate_multiple_variants():
    mock_client = AsyncMock()
    mock_client.run_workflow.return_value = WorkflowResult(
        prompt_id="concept-v",
        images={"save_image": ["/tmp/variant.png"]},
        success=True,
    )

    gen = FloraConceptGenerator(client=mock_client)
    concept = FloraConcept(
        biome="lush_jungle",
        plant_type="canopy_tree",
        traits=["broad leaves"],
        height_meters=10.0,
    )

    results = await gen.generate_variants(concept, output_dir=Path("/tmp"), count=3, seed=42)
    assert len(results) == 3
    assert mock_client.run_workflow.call_count == 3
