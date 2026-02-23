from __future__ import annotations

import os
import httpx

from .base import GenerationBackend, GenerationRequest, GenerationResult


class TripoBackend(GenerationBackend):
    def __init__(self, api_url: str = "https://api.tripo3d.ai/v2"):
        self.api_url = api_url
        self.api_key = os.environ.get("TRIPO_API_KEY", "")

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "type": "text_to_model",
            "prompt": request.prompt,
            "model_version": "v3.0-ultra",
            "face_limit": request.target_poly_count,
        }

        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{self.api_url}/task", json=payload, headers=headers
            )
            if resp.status_code != 200:
                return GenerationResult(success=False, error=resp.text)

            task_data = resp.json()
            task_id = task_data.get("data", {}).get("task_id", "")

            # Poll for completion
            for _ in range(60):
                import asyncio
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
