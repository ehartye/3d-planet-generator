from __future__ import annotations

from dataclasses import dataclass, field

from planetgen.spec.schema import PlanetSpec
from planetgen.generation.backends.base import GenerationRequest, GenerationResult
from planetgen.storage.naming import asset_name


@dataclass
class MineralTask:
    biome: str
    mineral_type: str
    variant: str = "A"
    planet_seed: int = 0

    def build_prompt(self) -> str:
        return (
            f"Game-ready 3D {self.mineral_type} mineral formation, "
            f"found in {self.biome.replace('_', ' ')} biome. "
            f"Stylized, suitable for isometric top-down game. "
            f"Sharp detail, interesting silhouette, roughly 1-2 meters tall. "
            f"Single isolated rock/mineral cluster on flat base."
        )

    @property
    def asset_id(self) -> str:
        return asset_name(self.biome, "Mineral", self.mineral_type, self.variant)


class MineralGenerator:
    def decompose(self, spec: PlanetSpec) -> list[MineralTask]:
        """Break a planet spec into individual mineral generation tasks."""
        tasks = []
        variants = ["A", "B", "C"]

        for biome in spec.biomes:
            for mineral in spec.mineral_profile:
                # Generate 2-3 variants per mineral per biome
                num_variants = min(3, max(2, int(biome.coverage * 5)))
                for i in range(num_variants):
                    tasks.append(MineralTask(
                        biome=biome.type,
                        mineral_type=mineral,
                        variant=variants[i % len(variants)],
                        planet_seed=spec.seed,
                    ))

        return tasks

    async def generate_one(
        self,
        task: MineralTask,
        router,
    ) -> GenerationResult:
        """Generate a single mineral asset."""
        request = GenerationRequest(
            prompt=task.build_prompt(),
            asset_category="mineral",
            target_poly_count=2000,
            output_format="fbx",
        )
        return await router.generate(request)
