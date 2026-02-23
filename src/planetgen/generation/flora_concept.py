from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from planetgen.textures.comfyui_client import ComfyUIClient, WorkflowResult


@dataclass
class FloraConcept:
    """Description of a flora concept to generate art for."""
    biome: str
    plant_type: str
    traits: list[str] = field(default_factory=list)
    height_meters: float = 2.0
    style: str = "stylized game asset"

    def build_prompt(self) -> str:
        biome_desc = self.biome.replace("_", " ")
        traits_desc = ", ".join(self.traits) if self.traits else "unique alien appearance"
        return (
            f"Concept art of a {self.plant_type.replace('_', ' ')}, "
            f"{biome_desc} biome alien plant, "
            f"{traits_desc}, "
            f"approximately {self.height_meters:.0f} meters tall, "
            f"{self.style}, "
            f"clean white background, front view, "
            f"highly detailed, sharp focus, "
            f"single isolated plant, no ground, no shadows"
        )


def build_concept_workflow(
    prompt: str,
    seed: int = 0,
    resolution: int = 1024,
    negative_prompt: str | None = None,
) -> dict:
    """Build a ComfyUI workflow for flora concept art generation.

    Uses FLUX for high-quality concept art with a clean background.
    """
    if negative_prompt is None:
        negative_prompt = (
            "blurry, low quality, watermark, text, multiple plants, "
            "ground, soil, pot, complex background, shadows on floor, "
            "photorealistic, photograph"
        )

    return {
        "1": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {
                "ckpt_name": "flux1-schnell.safetensors",
            },
        },
        "2": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": prompt,
                "clip": ["1", 1],
            },
        },
        "3": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": negative_prompt,
                "clip": ["1", 1],
            },
        },
        "4": {
            "class_type": "EmptyLatentImage",
            "inputs": {
                "width": resolution,
                "height": resolution,
                "batch_size": 1,
            },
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
            "inputs": {
                "samples": ["5", 0],
                "vae": ["1", 2],
            },
        },
        "7": {
            "class_type": "SaveImage",
            "inputs": {
                "images": ["6", 0],
                "filename_prefix": "flora_concept",
            },
        },
    }


# Flora types per biome category for decomposition
BIOME_FLORA_TYPES: dict[str, list[dict[str, any]]] = {
    "volcanic": [
        {"type": "fire_fern", "traits": ["heat resistant", "red-orange fronds", "ashen stem"], "height": 1.5, "complexity": "simple"},
        {"type": "magma_vine", "traits": ["glowing veins", "dark bark", "climbing"], "height": 3.0, "complexity": "complex"},
        {"type": "ash_shrub", "traits": ["gray foliage", "hardy", "low spreading"], "height": 0.8, "complexity": "simple"},
    ],
    "frozen": [
        {"type": "frost_pine", "traits": ["ice-crusted needles", "blue tint", "conical"], "height": 8.0, "complexity": "complex"},
        {"type": "snow_moss", "traits": ["white-blue patches", "ground cover"], "height": 0.2, "complexity": "simple"},
        {"type": "crystal_willow", "traits": ["frozen hanging branches", "translucent leaves"], "height": 5.0, "complexity": "complex"},
    ],
    "desert": [
        {"type": "spine_cactus", "traits": ["tall columnar", "spiral ridges", "red flowers"], "height": 4.0, "complexity": "simple"},
        {"type": "sand_palm", "traits": ["broad fan leaves", "thick trunk", "drought adapted"], "height": 6.0, "complexity": "complex"},
    ],
    "lush": [
        {"type": "canopy_tree", "traits": ["broad crown", "thick trunk", "hanging vines"], "height": 12.0, "complexity": "complex"},
        {"type": "fern_cluster", "traits": ["large fronds", "unfurling tips"], "height": 2.0, "complexity": "simple"},
        {"type": "flower_bush", "traits": ["colorful blooms", "dense foliage"], "height": 1.5, "complexity": "simple"},
    ],
    "crystal": [
        {"type": "crystal_cactus", "traits": ["faceted surfaces", "translucent body", "glowing tips"], "height": 2.0, "complexity": "complex"},
        {"type": "prism_flower", "traits": ["geometric petals", "refracting light"], "height": 0.5, "complexity": "simple"},
    ],
    "toxic": [
        {"type": "spore_tower", "traits": ["tall stalk", "bulbous top", "releasing spores"], "height": 4.0, "complexity": "complex"},
        {"type": "acid_creeper", "traits": ["corrosive sap", "neon green", "spreading"], "height": 1.0, "complexity": "simple"},
    ],
    "fungal": [
        {"type": "giant_mushroom", "traits": ["massive cap", "bioluminescent gills", "thick stem"], "height": 8.0, "complexity": "complex"},
        {"type": "shelf_fungus", "traits": ["layered brackets", "grows on surfaces"], "height": 0.5, "complexity": "simple"},
        {"type": "mycelium_web", "traits": ["glowing network", "ground spreading"], "height": 0.1, "complexity": "simple"},
    ],
    "metallic": [
        {"type": "wire_tree", "traits": ["metallic branches", "antenna-like leaves"], "height": 5.0, "complexity": "complex"},
        {"type": "rust_grass", "traits": ["metallic blades", "copper colored"], "height": 0.3, "complexity": "simple"},
    ],
}


class FloraConceptGenerator:
    """Generates concept art images for complex flora using ComfyUI + FLUX."""

    def __init__(self, client: ComfyUIClient | None = None):
        self.client = client or ComfyUIClient()

    async def generate(
        self,
        concept: FloraConcept,
        output_dir: Path,
        seed: int = 0,
    ) -> WorkflowResult:
        """Generate a single concept art image."""
        prompt = concept.build_prompt()
        workflow = build_concept_workflow(prompt=prompt, seed=seed)
        return await self.client.run_workflow({"prompt": workflow}, output_dir)

    async def generate_variants(
        self,
        concept: FloraConcept,
        output_dir: Path,
        count: int = 3,
        seed: int = 0,
    ) -> list[WorkflowResult]:
        """Generate multiple concept art variants for CLIP scoring."""
        results = []
        for i in range(count):
            result = await self.generate(concept, output_dir, seed=seed + i)
            results.append(result)
        return results
