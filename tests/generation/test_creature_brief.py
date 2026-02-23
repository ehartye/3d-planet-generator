import json

import pytest
from pydantic import ValidationError
from unittest.mock import AsyncMock, MagicMock, patch

from planetgen.generation.creature_brief import (
    CreatureBrief,
    BIOME_CREATURE_ARCHETYPES,
    HOSTILITY_NICHE_MAP,
    build_creature_prompt,
    generate_creature_brief,
    select_niche,
)


def test_creature_brief_valid():
    """Construct a CreatureBrief with all fields and verify it validates."""
    brief = CreatureBrief(
        species_name="Lava Stalker",
        biome="volcanic",
        ecological_niche="predator",
        hostility="high",
        locomotion="quadruped",
        size_category="large",
        physical_traits=["armored plates", "glowing cracks", "heat-resistant hide"],
        color_description="dark obsidian body with glowing orange veins",
        behavior_notes="Ambush predator that lurks near lava flows",
    )
    assert brief.species_name == "Lava Stalker"
    assert brief.biome == "volcanic"
    assert brief.ecological_niche == "predator"
    assert brief.hostility == "high"
    assert brief.locomotion == "quadruped"
    assert brief.size_category == "large"
    assert len(brief.physical_traits) == 3
    assert "armored plates" in brief.physical_traits
    assert brief.color_description == "dark obsidian body with glowing orange veins"
    assert "Ambush" in brief.behavior_notes


def test_creature_brief_invalid_niche():
    """Invalid ecological_niche raises ValidationError."""
    with pytest.raises(ValidationError):
        CreatureBrief(
            species_name="Bad Creature",
            biome="volcanic",
            ecological_niche="omnivore",  # invalid
            hostility="low",
            locomotion="bipedal",
            size_category="medium",
            physical_traits=["claws"],
            color_description="red",
            behavior_notes="walks around",
        )


def test_creature_brief_invalid_locomotion():
    """Invalid locomotion raises ValidationError."""
    with pytest.raises(ValidationError):
        CreatureBrief(
            species_name="Bad Creature",
            biome="volcanic",
            ecological_niche="predator",
            hostility="low",
            locomotion="teleporting",  # invalid
            size_category="medium",
            physical_traits=["claws"],
            color_description="red",
            behavior_notes="walks around",
        )


def test_biome_archetypes_coverage():
    """Verify at least 6 biome categories in BIOME_CREATURE_ARCHETYPES."""
    assert len(BIOME_CREATURE_ARCHETYPES) >= 6
    for biome, archetypes in BIOME_CREATURE_ARCHETYPES.items():
        assert isinstance(biome, str)
        assert len(archetypes) >= 2, f"Biome '{biome}' should have at least 2 archetypes"
        for archetype in archetypes:
            assert "name_prefix" in archetype
            assert "traits" in archetype
            assert "locomotion" in archetype


def test_select_niche_high_hostility():
    """High hostility yields predator-heavy niches."""
    options = HOSTILITY_NICHE_MAP["high"]
    # Verify the high-hostility pool is predator-heavy
    predator_count = sum(
        1 for n in options if n in ("apex_predator", "predator")
    )
    assert predator_count >= 2, "High hostility should have at least 2 predator-class niches"

    # Test deterministic selection
    result_0 = select_niche("high", 0)
    result_1 = select_niche("high", 1)
    assert result_0 in options
    assert result_1 in options
    # Index 0 and 1 should map to predator-class niches for high hostility
    assert result_0 in ("apex_predator", "predator", "scavenger")
    assert result_1 in ("apex_predator", "predator", "scavenger")


def test_select_niche_none_hostility():
    """None hostility yields ambient-heavy niches."""
    options = HOSTILITY_NICHE_MAP["none"]
    # Verify the none-hostility pool is ambient-heavy
    ambient_count = sum(1 for n in options if n == "ambient")
    assert ambient_count >= 2, "None hostility should have at least 2 ambient niches"

    result_0 = select_niche("none", 0)
    result_1 = select_niche("none", 1)
    assert result_0 == "ambient"
    assert result_1 == "ambient"


def test_build_creature_prompt_contains_key_info():
    """Prompt contains biome, hostility, niche, and archetype traits."""
    archetype = {
        "name_prefix": "Magma",
        "traits": ["heat-resistant", "molten skin"],
        "locomotion": "quadruped",
    }
    prompt = build_creature_prompt(
        biome="volcanic",
        hostility="high",
        archetype=archetype,
        niche="predator",
    )
    assert "volcanic" in prompt.lower()
    assert "high" in prompt.lower()
    assert "predator" in prompt.lower()
    assert "heat-resistant" in prompt.lower()
    assert "molten skin" in prompt.lower()
    assert "magma" in prompt.lower()
    # Should contain JSON schema or structure reference
    assert "species_name" in prompt
    assert "json" in prompt.lower()


@pytest.mark.asyncio
async def test_generate_creature_brief_mocked():
    """Mock the Claude API call and verify it returns a CreatureBrief."""
    mock_brief = {
        "species_name": "Lava Stalker",
        "biome": "volcanic",
        "ecological_niche": "predator",
        "hostility": "high",
        "locomotion": "quadruped",
        "size_category": "large",
        "physical_traits": ["armored plates", "glowing cracks"],
        "color_description": "dark obsidian with orange veins",
        "behavior_notes": "Ambush predator near lava flows",
    }

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps(mock_brief))]

    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    archetype = {
        "name_prefix": "Magma",
        "traits": ["heat-resistant", "molten skin"],
        "locomotion": "quadruped",
    }

    with patch(
        "planetgen.generation.creature_brief._get_client",
        return_value=mock_client,
    ):
        result = await generate_creature_brief(
            biome="volcanic",
            hostility="high",
            archetype=archetype,
            niche="predator",
        )

    assert result.species_name == "Lava Stalker"
    assert isinstance(result, CreatureBrief)
    assert result.biome == "volcanic"
    assert result.ecological_niche == "predator"
    assert result.locomotion == "quadruped"
    assert result.size_category == "large"
    mock_client.messages.create.assert_called_once()
