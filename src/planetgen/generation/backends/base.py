from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class GenerationRequest:
    prompt: str
    asset_category: str
    target_poly_count: int = 2000
    output_format: str = "fbx"
    concept_image_path: str | None = None
    style_preset: str | None = None


@dataclass
class GenerationResult:
    mesh_path: str = ""
    texture_paths: list[str] = field(default_factory=list)
    poly_count: int = 0
    success: bool = False
    error: str = ""


class GenerationBackend(ABC):
    @abstractmethod
    async def generate(self, request: GenerationRequest) -> GenerationResult:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        ...
