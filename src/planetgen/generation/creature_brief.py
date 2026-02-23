"""LLM-driven creature brief generator with biome archetypes and ecological niches.

Generates structured creature descriptions (CreatureBrief) using Claude API,
constrained by biome, hostility level, and ecological niche. Each brief
provides enough detail for downstream concept-art and 3D-generation stages.
"""

from __future__ import annotations

import json
import os
from typing import Literal

from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Pydantic model
# ---------------------------------------------------------------------------

class CreatureBrief(BaseModel):
    """Structured description of a creature for concept art generation."""

    species_name: str
    biome: str
    ecological_niche: Literal[
        "apex_predator", "predator", "prey", "scavenger", "ambient"
    ]
    hostility: Literal["none", "low", "medium", "high"]
    locomotion: Literal[
        "bipedal", "quadruped", "flying", "swimming", "slithering", "insectoid"
    ]
    size_category: Literal["tiny", "small", "medium", "large", "massive"]
    physical_traits: list[str]
    color_description: str
    behavior_notes: str


# ---------------------------------------------------------------------------
# Biome -> archetype lookup
# ---------------------------------------------------------------------------

BIOME_CREATURE_ARCHETYPES: dict[str, list[dict]] = {
    "volcanic": [
        {
            "name_prefix": "Magma",
            "traits": ["heat-resistant", "molten skin"],
            "locomotion": "quadruped",
        },
        {
            "name_prefix": "Ash",
            "traits": ["smoke-breathing", "charred scales"],
            "locomotion": "flying",
        },
        {
            "name_prefix": "Obsidian",
            "traits": ["armored plates", "glowing cracks"],
            "locomotion": "insectoid",
        },
    ],
    "frozen": [
        {
            "name_prefix": "Frost",
            "traits": ["thick fur", "ice-encrusted"],
            "locomotion": "quadruped",
        },
        {
            "name_prefix": "Glacier",
            "traits": ["translucent body", "cold aura"],
            "locomotion": "bipedal",
        },
        {
            "name_prefix": "Snow",
            "traits": ["white camouflage", "burrowing claws"],
            "locomotion": "slithering",
        },
    ],
    "desert": [
        {
            "name_prefix": "Sand",
            "traits": ["sand-colored carapace", "heat adapted"],
            "locomotion": "insectoid",
        },
        {
            "name_prefix": "Dune",
            "traits": ["long legs", "desert runner"],
            "locomotion": "quadruped",
        },
    ],
    "lush": [
        {
            "name_prefix": "Jungle",
            "traits": ["vine-like tendrils", "camouflage scales"],
            "locomotion": "quadruped",
        },
        {
            "name_prefix": "Canopy",
            "traits": ["gliding membranes", "prehensile tail"],
            "locomotion": "flying",
        },
        {
            "name_prefix": "Swamp",
            "traits": ["amphibious", "mucus coating"],
            "locomotion": "swimming",
        },
    ],
    "crystal": [
        {
            "name_prefix": "Prism",
            "traits": ["crystalline body", "refracting light"],
            "locomotion": "insectoid",
        },
        {
            "name_prefix": "Shard",
            "traits": ["sharp edges", "resonating hum"],
            "locomotion": "slithering",
        },
    ],
    "toxic": [
        {
            "name_prefix": "Bile",
            "traits": ["acid glands", "corroded skin"],
            "locomotion": "slithering",
        },
        {
            "name_prefix": "Spore",
            "traits": ["fungal growths", "toxic cloud"],
            "locomotion": "insectoid",
        },
    ],
}


# ---------------------------------------------------------------------------
# Hostility -> weighted niche pools
# ---------------------------------------------------------------------------

HOSTILITY_NICHE_MAP: dict[str, list[str]] = {
    "none": ["ambient", "ambient", "prey"],
    "low": ["ambient", "prey", "scavenger"],
    "medium": ["prey", "predator", "scavenger", "ambient"],
    "high": ["apex_predator", "predator", "predator", "scavenger"],
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def select_niche(hostility: str, index: int) -> str:
    """Deterministically select an ecological niche based on hostility.

    Uses modular indexing into the weighted pool so that a fixed index always
    returns the same niche for a given hostility level.
    """
    options = HOSTILITY_NICHE_MAP[hostility]
    return options[index % len(options)]


def _get_client():
    """Return an AsyncAnthropic client (same pattern as llm_generator)."""
    from anthropic import AsyncAnthropic

    return AsyncAnthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))


def build_creature_prompt(
    biome: str,
    hostility: str,
    archetype: dict,
    niche: str,
) -> str:
    """Build a prompt for Claude API to generate a full CreatureBrief JSON.

    The prompt includes the JSON schema of CreatureBrief and instructs the LLM
    to be creative while respecting biome / hostility / niche constraints.
    """
    schema_json = json.dumps(CreatureBrief.model_json_schema(), indent=2)

    name_prefix = archetype.get("name_prefix", "Unknown")
    traits = archetype.get("traits", [])
    locomotion = archetype.get("locomotion", "quadruped")
    traits_str = ", ".join(traits) if traits else "no specific traits"

    return f"""Generate a creative alien creature description as a JSON object.

Constraints:
- Biome: {biome}
- Hostility level: {hostility}
- Ecological niche: {niche}
- Name prefix suggestion: {name_prefix} (use as inspiration for species_name)
- Archetype traits: {traits_str}
- Suggested locomotion: {locomotion}

The creature should feel like it naturally belongs in a {biome} environment.
Its behavior and physical traits should reflect a {hostility}-hostility world
where it fills the {niche} ecological niche.

The output must be valid JSON matching this schema:
{schema_json}

Rules:
- species_name should be evocative and use the name prefix "{name_prefix}" as inspiration
- biome must be "{biome}"
- ecological_niche must be "{niche}"
- hostility must be "{hostility}"
- locomotion should be "{locomotion}" unless you have a compelling reason to change it
- physical_traits should include the archetype traits ({traits_str}) plus 1-3 additional creative traits
- color_description should be vivid and specific, suitable for concept art direction
- behavior_notes should be a 1-2 sentence description useful for concept artists

Return ONLY the JSON object, no markdown fences or explanation."""


# ---------------------------------------------------------------------------
# LLM generation
# ---------------------------------------------------------------------------

async def generate_creature_brief(
    biome: str,
    hostility: str,
    archetype: dict,
    niche: str,
    model: str = "claude-sonnet-4-6",
) -> CreatureBrief:
    """Call Claude API to generate a CreatureBrief from the given constraints.

    Follows the same async pattern used in ``llm_generator.py``.
    """
    client = _get_client()
    prompt = build_creature_prompt(biome, hostility, archetype, niche)

    response = await client.messages.create(
        model=model,
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = response.content[0].text

    # Strip markdown fences if present
    if raw_text.startswith("```"):
        raw_text = raw_text.split("\n", 1)[1].rsplit("```", 1)[0]

    data = json.loads(raw_text)
    return CreatureBrief.model_validate(data)
