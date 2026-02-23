from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from planetgen.generation.backends.base import (
    GenerationBackend,
    GenerationRequest,
    GenerationResult,
)


@dataclass
class Structure3DRequest:
    """Request to convert a structure concept image to a 3D model."""

    image_path: str
    structure_type: str
    target_poly_count: int = 15000
    grid_size: float = 2.0
    output_format: str = "glb"


class Structure3DGenerator:
    """Orchestrates image-to-3D generation for structures.

    Similar to Flora3DGenerator but tuned for structures with higher
    polygon budgets and grid-snap alignment.
    """

    def __init__(self) -> None:
        self._backends: dict[str, GenerationBackend] = {}

    def register_backend(self, name: str, backend: GenerationBackend) -> None:
        """Register a generation backend by name."""
        self._backends[name] = backend

    async def generate_from_concept(
        self,
        image_path: Path,
        structure_type: str,
        target_poly_count: int = 15000,
        backend: str = "local",
        fallback_backend: str | None = None,
    ) -> GenerationResult:
        """Generate a 3D model from a structure concept art image.

        Creates a GenerationRequest with asset_category="structure" and
        attempts the primary backend first, falling back if it fails.
        """
        request = GenerationRequest(
            prompt="",  # Not used for image-to-model
            asset_category="structure",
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

    def estimate_poly_budget(
        self, size_meters: tuple[float, float, float]
    ) -> int:
        """Estimate appropriate polygon count based on structure size.

        Returns:
            8000 for small structures (max dimension < 3m),
            15000 for medium structures (3-6m),
            20000 for large structures (> 6m).
        """
        max_dim = max(size_meters)
        if max_dim < 3:
            return 8000
        elif max_dim <= 6:
            return 15000
        else:
            return 20000
