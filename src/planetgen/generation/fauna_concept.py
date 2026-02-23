"""Multi-view fauna concept art generator for 3D reconstruction reference sheets.

Generates front, side, and three-quarter view concept art of creatures using
ComfyUI + FLUX.  Supports both individual view generation and combined
reference-sheet generation for downstream CLIP scoring and 3D reconstruction.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from planetgen.generation.creature_brief import CreatureBrief
from planetgen.textures.comfyui_client import ComfyUIClient, WorkflowResult


# ---------------------------------------------------------------------------
# View angle enum
# ---------------------------------------------------------------------------

class ViewAngle(Enum):
    """Camera angle for creature concept art generation."""

    FRONT = "front"
    SIDE = "side"
    THREE_QUARTER = "three_quarter"


# ---------------------------------------------------------------------------
# View-specific angle descriptions
# ---------------------------------------------------------------------------

_VIEW_DESCRIPTIONS: dict[ViewAngle, str] = {
    ViewAngle.FRONT: "front view, facing camera",
    ViewAngle.SIDE: "side profile, left-facing",
    ViewAngle.THREE_QUARTER: "three-quarter view, 3/4 angle",
}


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

def build_view_prompt(brief: CreatureBrief, view: ViewAngle) -> str:
    """Return a detailed prompt for generating one view of the creature.

    The prompt encodes species identity, biome context, physical description,
    the requested camera angle, and style directives suitable for a ComfyUI
    FLUX workflow.
    """
    traits_str = ", ".join(brief.physical_traits) if brief.physical_traits else "unique features"
    view_desc = _VIEW_DESCRIPTIONS[view]

    return (
        f"{view_desc} of a {brief.species_name}, "
        f"{brief.biome} biome creature, "
        f"{brief.locomotion} locomotion, {brief.size_category} sized, "
        f"{traits_str}, "
        f"{brief.color_description}, "
        f"concept art reference sheet style, clean white background, "
        f"full body visible, no cropping, game character design, highly detailed, "
        f"no background scenery, no multiple creatures"
    )


def build_reference_sheet_prompt(brief: CreatureBrief) -> str:
    """Return a prompt for generating ALL views on a single reference sheet.

    Produces a single image containing front, side, and three-quarter views
    arranged in a row -- useful for batch generation where one image captures
    all angles needed for 3D reconstruction.
    """
    traits_str = ", ".join(brief.physical_traits) if brief.physical_traits else "unique features"

    return (
        f"Character reference sheet with front view, side view, and three-quarter view "
        f"of {brief.species_name}, arranged in a row, "
        f"{brief.biome} biome creature, "
        f"{brief.locomotion} locomotion, {brief.size_category} sized, "
        f"{traits_str}, "
        f"{brief.color_description}, "
        f"concept art reference sheet style, clean white background, "
        f"full body visible, no cropping, game character design, highly detailed, "
        f"no background scenery, no multiple creatures"
    )


# ---------------------------------------------------------------------------
# Workflow builder
# ---------------------------------------------------------------------------

def build_fauna_view_workflow(
    prompt: str,
    seed: int = 0,
    resolution: int = 1024,
) -> dict:
    """Build a ComfyUI workflow dict for fauna concept art.

    Same 7-node FLUX pipeline as ``build_structure_workflow`` but with a
    fauna-specific negative prompt and ``fauna_concept`` filename prefix.
    """
    negative_prompt = (
        "blurry, low quality, watermark, text, "
        "multiple creatures, landscape, terrain, "
        "background scenery, humans, photorealistic"
    )

    return {
        "1": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": "flux1-schnell.safetensors"},
        },
        "2": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": prompt, "clip": ["1", 1]},
        },
        "3": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": negative_prompt, "clip": ["1", 1]},
        },
        "4": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": resolution, "height": resolution, "batch_size": 1},
        },
        "5": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["1", 0],
                "positive": ["2", 0],
                "negative": ["3", 0],
                "latent_image": ["4", 0],
                "seed": seed,
                "steps": 4,
                "cfg": 1.0,
                "sampler_name": "euler",
                "scheduler": "simple",
                "denoise": 1.0,
            },
        },
        "6": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["5", 0], "vae": ["1", 2]},
        },
        "7": {
            "class_type": "SaveImage",
            "inputs": {"images": ["6", 0], "filename_prefix": "fauna_concept"},
        },
    }


# ---------------------------------------------------------------------------
# Generator class
# ---------------------------------------------------------------------------

class FaunaConceptGenerator:
    """Generates multi-view fauna concept art images using ComfyUI + FLUX."""

    def __init__(self, client: ComfyUIClient | None = None):
        self.client = client or ComfyUIClient()

    async def generate_view(
        self,
        brief: CreatureBrief,
        view: ViewAngle,
        output_dir: Path,
        seed: int = 0,
    ) -> WorkflowResult:
        """Generate a single view of the creature."""
        prompt = build_view_prompt(brief, view)
        workflow = build_fauna_view_workflow(prompt=prompt, seed=seed)
        return await self.client.run_workflow({"prompt": workflow}, output_dir)

    async def generate_reference_sheet(
        self,
        brief: CreatureBrief,
        output_dir: Path,
        seed: int = 0,
    ) -> WorkflowResult:
        """Generate a reference sheet with all views in one image."""
        prompt = build_reference_sheet_prompt(brief)
        workflow = build_fauna_view_workflow(prompt=prompt, seed=seed)
        return await self.client.run_workflow({"prompt": workflow}, output_dir)

    async def generate_all_views(
        self,
        brief: CreatureBrief,
        output_dir: Path,
        seed: int = 0,
    ) -> dict[ViewAngle, WorkflowResult]:
        """Generate each view separately, returning a dict mapping view to result."""
        results: dict[ViewAngle, WorkflowResult] = {}
        for view in ViewAngle:
            results[view] = await self.generate_view(brief, view, output_dir, seed=seed)
        return results

    async def generate_candidates(
        self,
        brief: CreatureBrief,
        output_dir: Path,
        count: int = 3,
        seed: int = 0,
    ) -> list[WorkflowResult]:
        """Generate multiple reference sheet candidates for CLIP scoring.

        Each candidate uses a different seed offset so that downstream
        selection can pick the best result.
        """
        results: list[WorkflowResult] = []
        for i in range(count):
            result = await self.generate_reference_sheet(
                brief, output_dir, seed=seed + i
            )
            results.append(result)
        return results
