from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from planetgen.textures.comfyui_client import ComfyUIClient, WorkflowResult


@dataclass
class StructureConcept:
    """Description of a structure to generate concept art for."""
    biome: str
    structure_type: str
    traits: list[str] = field(default_factory=list)
    size_meters: tuple[float, float, float] = (4, 4, 4)
    style: str = "stylized game asset"

    def build_prompt(self) -> str:
        biome_desc = self.biome.replace("_", " ")
        traits_desc = ", ".join(self.traits) if self.traits else "weathered, ancient"
        w, d, h = self.size_meters
        return (
            f"Isometric 3/4 view concept art of a {self.structure_type.replace('_', ' ')}, "
            f"{biome_desc} biome, {traits_desc}, "
            f"approximately {w:.0f}x{d:.0f}x{h:.0f} meters, "
            f"{self.style}, "
            f"clean white background, "
            f"highly detailed architecture, sharp edges, "
            f"single isolated structure, top-down isometric perspective, "
            f"game environment prop"
        )


def build_structure_workflow(
    prompt: str,
    seed: int = 0,
    resolution: int = 1024,
) -> dict:
    """Build a ComfyUI workflow for structure concept art."""
    negative_prompt = (
        "blurry, low quality, watermark, text, "
        "multiple structures, landscape, terrain, "
        "people, characters, vehicles, "
        "photorealistic, photograph, complex background"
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
            "inputs": {"images": ["6", 0], "filename_prefix": "structure_concept"},
        },
    }


BIOME_STRUCTURE_TYPES: dict[str, list[dict]] = {
    "volcanic": [
        {"type": "obsidian_obelisk", "traits": ["tall dark spire", "carved runes", "glowing cracks"], "size": (2, 2, 6)},
        {"type": "lava_altar", "traits": ["sacrificial platform", "magma channels", "ancient stone"], "size": (4, 4, 2)},
        {"type": "basalt_arch", "traits": ["natural stone arch", "volcanic rock", "imposing"], "size": (6, 3, 5)},
    ],
    "frozen": [
        {"type": "ice_monolith", "traits": ["massive ice block", "frozen runes", "blue glow"], "size": (3, 3, 8)},
        {"type": "frost_shrine", "traits": ["crystalline dome", "frozen offerings", "icicle columns"], "size": (5, 5, 4)},
        {"type": "snow_cairn", "traits": ["stacked stones", "wind-worn", "ancient marker"], "size": (2, 2, 3)},
    ],
    "desert": [
        {"type": "sand_temple", "traits": ["half-buried", "sandstone columns", "hieroglyphs"], "size": (6, 6, 4)},
        {"type": "wind_pillar", "traits": ["eroded spire", "layered rock", "desert-worn"], "size": (2, 2, 7)},
    ],
    "lush": [
        {"type": "overgrown_ruin", "traits": ["vine-covered", "crumbling walls", "moss-laden"], "size": (5, 5, 3)},
        {"type": "tree_shrine", "traits": ["built into tree", "wooden beams", "nature reclaimed"], "size": (4, 4, 6)},
        {"type": "stone_circle", "traits": ["standing stones", "ancient ritual site", "lichen-covered"], "size": (8, 8, 3)},
    ],
    "crystal": [
        {"type": "crystal_spire", "traits": ["towering crystal", "refracting light", "geometric"], "size": (2, 2, 8)},
        {"type": "prism_gateway", "traits": ["archway of crystals", "rainbow light", "alien"], "size": (4, 2, 5)},
    ],
    "toxic": [
        {"type": "corroded_tower", "traits": ["melting metal", "acid-eaten", "leaning"], "size": (3, 3, 6)},
        {"type": "spore_hive", "traits": ["organic growth", "pulsing sacs", "toxic mist"], "size": (4, 4, 5)},
    ],
    "fungal": [
        {"type": "mushroom_tower", "traits": ["giant mushroom structure", "bioluminescent", "hollow interior"], "size": (4, 4, 8)},
        {"type": "mycelium_arch", "traits": ["organic archway", "glowing veins", "living structure"], "size": (5, 2, 4)},
    ],
    "metallic": [
        {"type": "scrap_monument", "traits": ["welded metal", "industrial", "antenna arrays"], "size": (4, 4, 7)},
        {"type": "rust_bunker", "traits": ["half-buried", "reinforced walls", "corroded door"], "size": (6, 4, 3)},
    ],
    "barren": [
        {"type": "crater_shrine", "traits": ["impact crater center", "strange metal", "alien origin"], "size": (5, 5, 2)},
        {"type": "dead_beacon", "traits": ["tall spire", "broken light", "abandoned technology"], "size": (2, 2, 8)},
    ],
}


class StructureConceptGenerator:
    """Generates concept art images for structures using ComfyUI + FLUX."""

    def __init__(self, client: ComfyUIClient | None = None):
        self.client = client or ComfyUIClient()

    async def generate(
        self,
        concept: StructureConcept,
        output_dir: Path,
        seed: int = 0,
    ) -> WorkflowResult:
        """Generate a single structure concept art image."""
        prompt = concept.build_prompt()
        workflow = build_structure_workflow(prompt=prompt, seed=seed)
        return await self.client.run_workflow({"prompt": workflow}, output_dir)

    async def generate_variants(
        self,
        concept: StructureConcept,
        output_dir: Path,
        count: int = 2,
        seed: int = 0,
    ) -> list[WorkflowResult]:
        """Generate multiple concept variants for selection."""
        results = []
        for i in range(count):
            result = await self.generate(concept, output_dir, seed=seed + i)
            results.append(result)
        return results
