from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from planetgen.generation.backends.base import (
    GenerationBackend,
    GenerationRequest,
    GenerationResult,
)

SIZE_POLY_BUDGETS: dict[str, int] = {
    "tiny": 3000,       # insects, small critters
    "small": 5000,      # cat-sized creatures
    "medium": 10000,    # wolf-sized creatures
    "large": 15000,     # bear-sized creatures
    "massive": 20000,   # dragon-sized creatures
}


@dataclass
class Fauna3DRequest:
    """Request to convert a fauna concept image to a 3D model."""

    image_path: str
    species_name: str
    size_category: str
    target_poly_count: int = 10000
    output_format: str = "glb"


class Fauna3DGenerator:
    """Orchestrates image-to-3D generation for fauna creatures.

    Uses Tripo (cloud) as the primary backend and TRELLIS (local) as
    fallback.  Polygon budgets are size-dependent, ranging from 3K for
    tiny creatures up to 20K for massive ones.
    """

    def __init__(self) -> None:
        self._backends: dict[str, GenerationBackend] = {}

    def register_backend(self, name: str, backend: GenerationBackend) -> None:
        """Register a generation backend by name."""
        self._backends[name] = backend

    def get_poly_budget(self, size_category: str) -> int:
        """Look up polygon budget for a size category.

        Returns the budget from SIZE_POLY_BUDGETS if the category is
        known, otherwise defaults to 10000 (medium).
        """
        return SIZE_POLY_BUDGETS.get(size_category, 10000)

    async def generate_from_concept(
        self,
        image_path: Path,
        species_name: str,
        size_category: str = "medium",
        backend: str = "cloud",
        fallback_backend: str | None = "local",
    ) -> GenerationResult:
        """Generate a 3D model from a fauna concept art image.

        Creates a GenerationRequest with asset_category="fauna" and a
        poly budget derived from the size category.  Tries the primary
        backend first (cloud / Tripo), falling back if it fails.
        """
        poly_budget = self.get_poly_budget(size_category)

        request = GenerationRequest(
            prompt="",  # Not used for image-to-model
            asset_category="fauna",
            target_poly_count=poly_budget,
            concept_image_path=str(image_path),
            output_format="glb",
        )

        # Try primary backend
        primary_result: GenerationResult | None = None
        primary = self._backends.get(backend)
        if primary:
            primary_result = await primary.generate(request)
            if primary_result.success:
                return primary_result

        # Try fallback
        if fallback_backend:
            fallback = self._backends.get(fallback_backend)
            if fallback:
                return await fallback.generate(request)

        # Return primary backend's error if available, otherwise a generic one
        if primary_result is not None:
            return primary_result

        return GenerationResult(
            success=False,
            error=f"No available backend (tried: {backend}, fallback: {fallback_backend})",
        )

    async def generate_with_retries(
        self,
        image_path: Path,
        species_name: str,
        size_category: str = "medium",
        backend: str = "cloud",
        fallback_backend: str | None = "local",
        max_retries: int = 2,
    ) -> GenerationResult:
        """Generate a 3D model with automatic retries.

        Attempts generate_from_concept up to *max_retries + 1* times.
        Returns the first successful result.  If every attempt fails,
        returns the last error result.
        """
        last_result = GenerationResult(
            success=False, error="No generation attempts made"
        )

        for _ in range(max_retries + 1):
            last_result = await self.generate_from_concept(
                image_path=image_path,
                species_name=species_name,
                size_category=size_category,
                backend=backend,
                fallback_backend=fallback_backend,
            )
            if last_result.success:
                return last_result

        return last_result
