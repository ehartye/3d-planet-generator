from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from planetgen.textures.comfyui_client import ComfyUIClient, WorkflowResult


@dataclass
class PBRMapSet:
    """Collection of PBR texture map paths."""
    albedo: str | None = None
    normal: str | None = None
    roughness: str | None = None
    metallic: str | None = None
    ao: str | None = None
    height: str | None = None
    emissive: str | None = None

    def present_maps(self) -> list[str]:
        """Return list of map types that have paths set."""
        maps = []
        for field_name in ["albedo", "normal", "roughness", "metallic", "ao", "height", "emissive"]:
            if getattr(self, field_name) is not None:
                maps.append(field_name)
        return maps

    def is_complete(self, required: list[str] | None = None) -> bool:
        """Check if all required PBR maps are present."""
        required = required or ["albedo", "normal", "roughness"]
        return all(r in self.present_maps() for r in required)


def build_chord_workflow(input_image_path: str) -> dict:
    """Build a ComfyUI workflow JSON for CHORD PBR estimation.

    CHORD (Ubisoft) extracts svBRDF maps from a single albedo image.
    This is a simplified workflow — production would load from
    comfyui_workflows/chord_pbr.json.
    """
    return {
        "1": {
            "class_type": "LoadImage",
            "inputs": {
                "image": input_image_path,
            },
        },
        "2": {
            "class_type": "CHORD_svBRDF",
            "inputs": {
                "image": ["1", 0],
                "resolution": 1024,
            },
        },
        "3": {
            "class_type": "SaveImage",
            "inputs": {
                "images": ["2", 0],
                "filename_prefix": "normal",
            },
            "_meta": {"title": "normal_save"},
        },
        "4": {
            "class_type": "SaveImage",
            "inputs": {
                "images": ["2", 1],
                "filename_prefix": "roughness",
            },
            "_meta": {"title": "roughness_save"},
        },
        "5": {
            "class_type": "SaveImage",
            "inputs": {
                "images": ["2", 2],
                "filename_prefix": "metallic",
            },
            "_meta": {"title": "metallic_save"},
        },
        "6": {
            "class_type": "SaveImage",
            "inputs": {
                "images": ["2", 3],
                "filename_prefix": "ao",
            },
            "_meta": {"title": "ao_save"},
        },
    }


# Map ComfyUI output node names to PBR map types
_NODE_TO_MAP = {
    "normal_save": "normal",
    "roughness_save": "roughness",
    "metallic_save": "metallic",
    "ao_save": "ao",
}


class PBRExtractor:
    """Extracts PBR maps from an albedo texture using CHORD via ComfyUI."""

    def __init__(self, client: ComfyUIClient | None = None):
        self.client = client or ComfyUIClient()

    async def extract(
        self,
        albedo_path: Path,
        output_dir: Path,
    ) -> PBRMapSet:
        """Run CHORD on an albedo image and return the PBR map set."""
        workflow = build_chord_workflow(str(albedo_path))
        result = await self.client.run_workflow({"prompt": workflow}, output_dir)

        if not result.success:
            return PBRMapSet(albedo=str(albedo_path))

        # Build PBR map set from workflow output
        maps = PBRMapSet(albedo=str(albedo_path))

        for node_id, paths in result.images.items():
            map_type = _NODE_TO_MAP.get(node_id)
            if map_type and paths:
                setattr(maps, map_type, paths[0])

        return maps
