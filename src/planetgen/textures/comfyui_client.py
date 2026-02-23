from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path

import httpx


@dataclass
class WorkflowResult:
    prompt_id: str = ""
    images: dict[str, list[str]] = field(default_factory=dict)
    success: bool = False
    error: str = ""


class ComfyUIClient:
    """Async client for the ComfyUI REST API."""

    def __init__(self, base_url: str = "http://localhost:8188", timeout: float = 300.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def submit_workflow(self, workflow: dict) -> str:
        """Submit a workflow to ComfyUI and return the prompt_id."""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self.base_url}/prompt",
                json={"prompt": workflow.get("prompt", workflow)},
            )
            if response.status_code != 200:
                raise RuntimeError(f"ComfyUI submit failed: {response.status_code} {response.text}")
            data = response.json()
            return data["prompt_id"]

    async def get_result(self, prompt_id: str) -> WorkflowResult:
        """Check the history for a completed prompt and return results."""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{self.base_url}/history/{prompt_id}")
            if response.status_code != 200:
                return WorkflowResult(prompt_id=prompt_id, error=f"HTTP {response.status_code}")

            history = response.json()
            if prompt_id not in history:
                return WorkflowResult(prompt_id=prompt_id, error="Not found in history")

            entry = history[prompt_id]
            status = entry.get("status", {})

            if not status.get("completed", False):
                return WorkflowResult(prompt_id=prompt_id, error="Not completed")

            # Extract output images
            outputs = entry.get("outputs", {})
            images: dict[str, list[str]] = {}
            for node_id, node_output in outputs.items():
                if "images" in node_output:
                    images[node_id] = [
                        img["filename"] for img in node_output["images"]
                    ]

            return WorkflowResult(
                prompt_id=prompt_id,
                images=images,
                success=True,
            )

    async def wait_for_result(
        self, prompt_id: str, poll_interval: float = 1.0
    ) -> WorkflowResult:
        """Poll until the workflow completes or times out."""
        elapsed = 0.0
        while elapsed < self.timeout:
            result = await self.get_result(prompt_id)
            if result.success or (result.error and result.error != "Not completed"):
                return result
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        return WorkflowResult(prompt_id=prompt_id, error="Timeout")

    async def download_image(
        self, filename: str, subfolder: str, output_path: Path
    ) -> None:
        """Download a generated image from ComfyUI output."""
        params = {"filename": filename, "subfolder": subfolder, "type": "output"}
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.get(f"{self.base_url}/view", params=params)
            if response.status_code != 200:
                raise RuntimeError(f"Download failed: {response.status_code}")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(response.content)

    async def run_workflow(
        self, workflow: dict, output_dir: Path
    ) -> WorkflowResult:
        """Submit workflow, wait for completion, download all output images."""
        prompt_id = await self.submit_workflow(workflow)
        result = await self.wait_for_result(prompt_id)

        if not result.success:
            return result

        # Download all output images
        downloaded: dict[str, list[str]] = {}
        for node_id, filenames in result.images.items():
            downloaded[node_id] = []
            for fname in filenames:
                out_path = output_dir / fname
                await self.download_image(fname, "", out_path)
                downloaded[node_id].append(str(out_path))

        result.images = downloaded
        return result
