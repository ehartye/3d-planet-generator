from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from planetgen.generation.backends.base import (
    GenerationBackend,
    GenerationRequest,
    GenerationResult,
)


@dataclass
class ImageToModelRequest:
    """Request to convert a concept image to a 3D model."""
    image_path: str
    asset_category: str = "flora_complex"
    target_poly_count: int = 8000
    output_format: str = "glb"


class TrellisBackend(GenerationBackend):
    """Local TRELLIS.2 image-to-3D backend.

    Runs TRELLIS.2 (4B parameter model) locally on GPU.
    In production, this calls the TRELLIS Python API.
    """

    def __init__(self, model_name: str = "microsoft/TRELLIS.2-4B"):
        self.model_name = model_name
        self._model = None

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        """Generate 3D model from concept image using TRELLIS.2.

        In production, this would:
        1. Load/cache the TRELLIS model
        2. Preprocess the input image (remove background if needed)
        3. Run inference
        4. Export the mesh to GLB/FBX
        """
        if request.concept_image_path is None:
            return GenerationResult(
                success=False,
                error="TRELLIS requires a concept image (concept_image_path)",
            )

        # Placeholder: actual TRELLIS inference would happen here
        # For now, return a stub result indicating the pipeline structure
        return GenerationResult(
            success=False,
            error="TRELLIS model not loaded (GPU required)",
        )

    async def health_check(self) -> bool:
        """Check if TRELLIS model is available."""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False


class TripoImageBackend(GenerationBackend):
    """Cloud Tripo API backend for image-to-3D conversion."""

    def __init__(self, api_url: str = "https://api.tripo3d.ai/v2"):
        self.api_url = api_url
        import os
        self.api_key = os.environ.get("TRIPO_API_KEY", "")

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        """Generate 3D model from image via Tripo API.

        Uses 'image_to_model' task type instead of 'text_to_model'.
        """
        if request.concept_image_path is None:
            return GenerationResult(
                success=False,
                error="Tripo image-to-model requires a concept image",
            )

        import httpx
        import asyncio

        headers = {"Authorization": f"Bearer {self.api_key}"}

        # Upload image first, then create task
        async with httpx.AsyncClient(timeout=120) as client:
            # Upload the image
            with open(request.concept_image_path, "rb") as f:
                upload_resp = await client.post(
                    f"{self.api_url}/upload",
                    headers=headers,
                    files={"file": f},
                )
            if upload_resp.status_code != 200:
                return GenerationResult(
                    success=False, error=f"Upload failed: {upload_resp.text}"
                )

            file_token = upload_resp.json().get("data", {}).get("image_token", "")

            # Create image-to-model task
            payload = {
                "type": "image_to_model",
                "file": {"type": "image", "file_token": file_token},
                "model_version": "v3.0-ultra",
                "face_limit": request.target_poly_count,
            }

            resp = await client.post(
                f"{self.api_url}/task", json=payload, headers=headers
            )
            if resp.status_code != 200:
                return GenerationResult(success=False, error=resp.text)

            task_id = resp.json().get("data", {}).get("task_id", "")

            # Poll for completion
            for _ in range(60):
                await asyncio.sleep(2)
                status_resp = await client.get(
                    f"{self.api_url}/task/{task_id}", headers=headers
                )
                status = status_resp.json().get("data", {}).get("status", "")
                if status == "success":
                    output = status_resp.json()["data"]["output"]
                    return GenerationResult(
                        mesh_path=output.get("model", ""),
                        texture_paths=[output.get("rendered_image", "")],
                        poly_count=request.target_poly_count,
                        success=True,
                    )
                elif status == "failed":
                    return GenerationResult(success=False, error="Task failed")

        return GenerationResult(success=False, error="Timeout")

    async def health_check(self) -> bool:
        return bool(self.api_key)


class Flora3DGenerator:
    """Orchestrates image-to-3D generation for complex flora."""

    def __init__(self):
        self._backends: dict[str, GenerationBackend] = {}

    def register_backend(self, name: str, backend: GenerationBackend) -> None:
        self._backends[name] = backend

    async def generate_from_image(
        self,
        image_path: Path,
        target_poly_count: int = 8000,
        backend: str = "local",
        fallback_backend: str | None = None,
    ) -> GenerationResult:
        """Generate a 3D model from a concept art image.

        Tries the primary backend first, falls back if it fails.
        """
        request = GenerationRequest(
            prompt="",  # Not used for image-to-model
            asset_category="flora_complex",
            target_poly_count=target_poly_count,
            concept_image_path=str(image_path),
            output_format="glb",
        )

        # Try primary backend
        primary = self._backends.get(backend)
        if primary:
            result = await primary.generate(request)
            if result.success:
                return result

        # Try fallback
        if fallback_backend:
            fallback = self._backends.get(fallback_backend)
            if fallback:
                return await fallback.generate(request)

        return GenerationResult(
            success=False,
            error=f"No available backend (tried: {backend}, fallback: {fallback_backend})",
        )
