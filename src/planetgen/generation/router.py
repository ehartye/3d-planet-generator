from __future__ import annotations

from planetgen.config import load_config
from planetgen.generation.backends.base import (
    GenerationBackend, GenerationRequest, GenerationResult,
)


class GenerationRouter:
    def __init__(self):
        self._config = load_config()
        self._backends: dict[str, GenerationBackend] = {}

    def register_backend(self, name: str, backend: GenerationBackend) -> None:
        self._backends[name] = backend

    def select_backend(self, request: GenerationRequest) -> str:
        routing = self._config.routing
        category_map = {
            "mineral": routing.minerals,
            "flora_simple": routing.flora_simple,
            "flora_complex": routing.flora_complex,
            "fauna": routing.fauna,
            "structure": routing.structures,
            "texture": routing.textures,
        }
        return category_map.get(request.asset_category, routing.fallback)

    async def generate(
        self,
        request: GenerationRequest,
        backend_override: str | None = None,
    ) -> GenerationResult:
        backend_name = backend_override or self.select_backend(request)
        backend = self._backends.get(backend_name)
        if not backend:
            return GenerationResult(
                success=False,
                error=f"No backend registered for '{backend_name}'",
            )
        return await backend.generate(request)
