from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from planetgen.textures.comfyui_client import ComfyUIClient, WorkflowResult


@dataclass
class TextureRequest:
    biome_type: str
    texture_type: str
    resolution: int = 1024
    seed: int = 0
    hue_range: tuple[float, float] | None = None
    saturation_range: tuple[float, float] | None = None

    def build_prompt(self) -> str:
        biome_desc = self.biome_type.replace("_", " ")
        return (
            f"Seamless tiling {self.texture_type.replace('_', ' ')} texture, "
            f"{biome_desc} biome, top-down view, "
            f"highly detailed, PBR-ready surface material, "
            f"game asset texture, uniform lighting, no shadows, "
            f"tileable seamless pattern"
        )


def build_flux_tiling_workflow(
    prompt: str,
    resolution: int = 1024,
    seed: int = 0,
) -> dict:
    """Build a ComfyUI workflow JSON for FLUX with tiling mode.

    This is a simplified workflow structure — the actual ComfyUI workflow
    would be loaded from comfyui_workflows/ JSON files in production.
    """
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
            "class_type": "EmptyLatentImage",
            "inputs": {
                "width": resolution,
                "height": resolution,
                "batch_size": 1,
            },
        },
        "4": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["1", 0],
                "positive": ["2", 0],
                "negative": ["5", 0],
                "latent_image": ["3", 0],
                "seed": seed,
                "steps": 4,
                "cfg": 1.0,
                "sampler_name": "euler",
                "scheduler": "simple",
                "denoise": 1.0,
            },
        },
        "5": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": "blurry, low quality, watermark, text, border, frame",
                "clip": ["1", 1],
            },
        },
        "6": {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["4", 0],
                "vae": ["1", 2],
            },
        },
        "7": {
            "class_type": "SaveImage",
            "inputs": {
                "images": ["6", 0],
                "filename_prefix": "tiling_texture",
            },
        },
    }


BIOME_TEXTURE_TYPES = {
    "default": ["ground", "rock", "detail", "transition"],
    "volcanic": ["lava_rock", "basalt_ground", "ash", "magma_crust"],
    "frozen": ["snow_ground", "ice", "frost_rock", "permafrost"],
    "desert": ["sand", "dry_rock", "cracked_earth", "sandstone"],
    "lush": ["grass", "dirt", "moss_rock", "leaf_litter"],
    "oceanic": ["coral", "wet_sand", "seabed", "barnacle_rock"],
    "crystal": ["crystal_ground", "geode_rock", "prism_surface", "quartz_sand"],
    "toxic": ["acid_ground", "corroded_rock", "spore_surface", "toxic_mud"],
    "barren": ["dust", "crater_rock", "dead_soil", "gravel"],
    "fungal": ["mycelium_ground", "spore_carpet", "cap_surface", "biolum_moss"],
    "metallic": ["rust_ground", "metal_plate", "scrap_surface", "magnetic_rock"],
}


class TilingTextureGenerator:
    def __init__(self, client: ComfyUIClient | None = None):
        self.client = client or ComfyUIClient()

    def get_texture_types(self, biome_type: str) -> list[str]:
        """Get the list of texture types needed for a biome."""
        # Match by prefix (e.g., "lava_fields" matches "volcanic" key via planet class)
        for key, types in BIOME_TEXTURE_TYPES.items():
            if key != "default" and key in biome_type:
                return types
        return BIOME_TEXTURE_TYPES["default"]

    async def generate(
        self,
        request: TextureRequest,
        output_dir: Path,
    ) -> WorkflowResult:
        """Generate a single tiling texture via ComfyUI."""
        prompt = request.build_prompt()
        workflow = build_flux_tiling_workflow(
            prompt=prompt,
            resolution=request.resolution,
            seed=request.seed,
        )
        return await self.client.run_workflow({"prompt": workflow}, output_dir)

    def decompose_biome_textures(
        self, biome_type: str, seed: int, resolution: int = 2048
    ) -> list[TextureRequest]:
        """Generate texture requests for all texture types needed by a biome."""
        texture_types = self.get_texture_types(biome_type)
        return [
            TextureRequest(
                biome_type=biome_type,
                texture_type=tex_type,
                resolution=resolution,
                seed=seed + i,
            )
            for i, tex_type in enumerate(texture_types)
        ]
