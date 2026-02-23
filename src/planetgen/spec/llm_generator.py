from __future__ import annotations

import json
import os

from planetgen.spec.schema import PlanetSpec


def _get_client():
    from anthropic import AsyncAnthropic
    return AsyncAnthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))


def build_prompt(description: str) -> str:
    schema_json = json.dumps(PlanetSpec.model_json_schema(), indent=2)
    return f"""Generate a PlanetSpec JSON for the following planet description.

Description: {description}

The output must be valid JSON matching this schema:
{schema_json}

Rules:
- Biome coverages must sum to exactly 1.0
- Choose 2-5 biomes that fit the description
- Pick a color palette that matches the planet's mood
- Include 3-6 minerals appropriate to the planet type
- The seed field will be provided separately — use 0 as placeholder

Return ONLY the JSON object, no markdown fences or explanation."""


async def generate_spec_from_description(
    description: str,
    seed: int,
    model: str = "claude-sonnet-4-6",
) -> PlanetSpec:
    client = _get_client()
    prompt = build_prompt(description)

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
    data["seed"] = seed
    return PlanetSpec.model_validate(data)
