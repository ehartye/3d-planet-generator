import pytest
from unittest.mock import AsyncMock
from pathlib import Path

from planetgen.generation.fauna_concept import (
    ViewAngle,
    build_view_prompt,
    build_reference_sheet_prompt,
    build_fauna_view_workflow,
    FaunaConceptGenerator,
)
from planetgen.generation.creature_brief import CreatureBrief
from planetgen.textures.comfyui_client import WorkflowResult


def _make_brief(**overrides) -> CreatureBrief:
    """Helper to create a CreatureBrief with sensible defaults."""
    defaults = dict(
        species_name="Test Beast",
        biome="volcanic",
        ecological_niche="predator",
        hostility="high",
        locomotion="quadruped",
        size_category="large",
        physical_traits=["armored plates", "glowing cracks"],
        color_description="dark red with orange veins",
        behavior_notes="aggressive ambush predator",
    )
    defaults.update(overrides)
    return CreatureBrief(**defaults)


# ---- ViewAngle enum -------------------------------------------------------

def test_view_angle_values():
    """ViewAngle enum has front, side, and three_quarter members."""
    assert ViewAngle.FRONT.value == "front"
    assert ViewAngle.SIDE.value == "side"
    assert ViewAngle.THREE_QUARTER.value == "three_quarter"
    # Ensure exactly 3 members
    assert len(ViewAngle) == 3


# ---- build_view_prompt -----------------------------------------------------

def test_build_view_prompt_front():
    """Front view prompt contains 'front view', species name, biome, traits."""
    brief = _make_brief()
    prompt = build_view_prompt(brief, ViewAngle.FRONT)
    prompt_lower = prompt.lower()

    assert "front view" in prompt_lower
    assert "test beast" in prompt_lower
    assert "volcanic" in prompt_lower
    assert "armored plates" in prompt_lower
    assert "dark red" in prompt_lower
    assert "quadruped" in prompt_lower
    assert "large" in prompt_lower
    # Style suffixes
    assert "concept art" in prompt_lower
    assert "white background" in prompt_lower
    # Negative concepts
    assert "no background scenery" in prompt_lower
    assert "no multiple creatures" in prompt_lower


def test_build_view_prompt_side():
    """Side view prompt contains 'side profile'."""
    brief = _make_brief()
    prompt = build_view_prompt(brief, ViewAngle.SIDE)
    prompt_lower = prompt.lower()

    assert "side profile" in prompt_lower
    assert "test beast" in prompt_lower


def test_build_view_prompt_three_quarter():
    """Three-quarter view prompt contains 'three-quarter view'."""
    brief = _make_brief()
    prompt = build_view_prompt(brief, ViewAngle.THREE_QUARTER)
    prompt_lower = prompt.lower()

    assert "three-quarter view" in prompt_lower
    assert "test beast" in prompt_lower


# ---- build_reference_sheet_prompt ------------------------------------------

def test_build_reference_sheet_prompt():
    """Reference sheet prompt contains 'reference sheet', all three views."""
    brief = _make_brief(species_name="Lava Stalker")
    prompt = build_reference_sheet_prompt(brief)
    prompt_lower = prompt.lower()

    assert "reference sheet" in prompt_lower
    assert "front view" in prompt_lower
    assert "side view" in prompt_lower
    assert "three-quarter view" in prompt_lower
    assert "lava stalker" in prompt_lower
    assert "concept art" in prompt_lower
    assert "white background" in prompt_lower


# ---- build_fauna_view_workflow ---------------------------------------------

def test_build_fauna_view_workflow_structure():
    """Workflow dict has 7 nodes with correct class types."""
    workflow = build_fauna_view_workflow(
        prompt="A fierce volcanic quadruped, front view",
        seed=42,
        resolution=1024,
    )
    assert isinstance(workflow, dict)
    assert len(workflow) == 7

    # Verify all expected class types are present
    class_types = {node["class_type"] for node in workflow.values()}
    assert "CheckpointLoaderSimple" in class_types
    assert "CLIPTextEncode" in class_types
    assert "EmptyLatentImage" in class_types
    assert "KSampler" in class_types
    assert "VAEDecode" in class_types
    assert "SaveImage" in class_types


def test_build_fauna_view_workflow_negative_prompt():
    """Workflow negative prompt contains fauna-specific terms."""
    workflow = build_fauna_view_workflow(prompt="test", seed=0)
    # Find the negative CLIPTextEncode (node "3")
    neg_text = workflow["3"]["inputs"]["text"]
    neg_lower = neg_text.lower()

    assert "blurry" in neg_lower
    assert "multiple creatures" in neg_lower
    assert "background scenery" in neg_lower
    assert "humans" in neg_lower


def test_build_fauna_view_workflow_filename_prefix():
    """Workflow SaveImage node uses 'fauna_concept' prefix."""
    workflow = build_fauna_view_workflow(prompt="test", seed=0)
    save_node = workflow["7"]
    assert save_node["inputs"]["filename_prefix"] == "fauna_concept"


def test_build_fauna_view_workflow_seed_and_resolution():
    """Workflow respects seed and resolution arguments."""
    workflow = build_fauna_view_workflow(prompt="test", seed=123, resolution=512)
    sampler = workflow["5"]["inputs"]
    assert sampler["seed"] == 123
    latent = workflow["4"]["inputs"]
    assert latent["width"] == 512
    assert latent["height"] == 512


# ---- FaunaConceptGenerator.generate_view -----------------------------------

@pytest.mark.asyncio
async def test_generate_view_calls_client():
    """generate_view calls client.run_workflow with correct output_dir."""
    mock_client = AsyncMock()
    mock_client.run_workflow = AsyncMock(
        return_value=WorkflowResult(prompt_id="fauna-1", success=True)
    )

    gen = FaunaConceptGenerator(client=mock_client)
    brief = _make_brief()
    result = await gen.generate_view(brief, ViewAngle.FRONT, Path("/tmp/test"))

    assert result.success
    assert result.prompt_id == "fauna-1"
    mock_client.run_workflow.assert_called_once()
    # Verify output_dir was passed
    call_args = mock_client.run_workflow.call_args
    assert call_args[0][1] == Path("/tmp/test") or call_args[1].get("output_dir") == Path("/tmp/test")


# ---- FaunaConceptGenerator.generate_reference_sheet ------------------------

@pytest.mark.asyncio
async def test_generate_reference_sheet_calls_client():
    """generate_reference_sheet calls client.run_workflow once."""
    mock_client = AsyncMock()
    mock_client.run_workflow = AsyncMock(
        return_value=WorkflowResult(prompt_id="sheet-1", success=True)
    )

    gen = FaunaConceptGenerator(client=mock_client)
    brief = _make_brief()
    result = await gen.generate_reference_sheet(brief, Path("/tmp/test"))

    assert result.success
    mock_client.run_workflow.assert_called_once()


# ---- FaunaConceptGenerator.generate_all_views ------------------------------

@pytest.mark.asyncio
async def test_generate_all_views_returns_three():
    """generate_all_views returns a dict with one result per ViewAngle."""
    mock_client = AsyncMock()
    mock_client.run_workflow = AsyncMock(
        return_value=WorkflowResult(prompt_id="view-ok", success=True)
    )

    gen = FaunaConceptGenerator(client=mock_client)
    brief = _make_brief()
    results = await gen.generate_all_views(brief, Path("/tmp/test"))

    assert isinstance(results, dict)
    assert len(results) == 3
    assert ViewAngle.FRONT in results
    assert ViewAngle.SIDE in results
    assert ViewAngle.THREE_QUARTER in results
    for view, result in results.items():
        assert result.success
    assert mock_client.run_workflow.call_count == 3


# ---- FaunaConceptGenerator.generate_candidates -----------------------------

@pytest.mark.asyncio
async def test_generate_candidates_count():
    """generate_candidates(count=3) returns 3 results."""
    mock_client = AsyncMock()
    mock_client.run_workflow = AsyncMock(
        return_value=WorkflowResult(prompt_id="cand-ok", success=True)
    )

    gen = FaunaConceptGenerator(client=mock_client)
    brief = _make_brief()
    results = await gen.generate_candidates(brief, Path("/tmp/test"), count=3)

    assert isinstance(results, list)
    assert len(results) == 3
    for r in results:
        assert r.success
    assert mock_client.run_workflow.call_count == 3


@pytest.mark.asyncio
async def test_generate_candidates_uses_different_seeds():
    """generate_candidates passes different seeds to each workflow."""
    captured_workflows = []

    async def capture_workflow(workflow, output_dir):
        captured_workflows.append(workflow)
        return WorkflowResult(prompt_id="cand", success=True)

    mock_client = AsyncMock()
    mock_client.run_workflow = AsyncMock(side_effect=capture_workflow)

    gen = FaunaConceptGenerator(client=mock_client)
    brief = _make_brief()
    await gen.generate_candidates(brief, Path("/tmp/test"), count=3, seed=100)

    # Extract seeds from the captured workflows
    seeds = []
    for wf in captured_workflows:
        prompt_data = wf.get("prompt", wf)
        sampler_inputs = prompt_data["5"]["inputs"]
        seeds.append(sampler_inputs["seed"])

    # All seeds should be different
    assert len(set(seeds)) == 3
