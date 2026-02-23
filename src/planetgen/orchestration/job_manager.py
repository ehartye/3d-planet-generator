"""Planet Job Manager -- orchestrates the full generation pipeline for a single planet.

Coordinates: spec -> decompose all asset types -> enqueue tasks -> collect results
-> validate -> package.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from planetgen.spec.schema import PlanetSpec
from planetgen.generation.minerals import MineralGenerator, MineralTask
from planetgen.generation.flora import FloraDecomposer, FloraTask
from planetgen.generation.fauna import FaunaDecomposer, FaunaTask
from planetgen.generation.structures import StructureDecomposer, StructureTask
from planetgen.orchestration.tasks import (
    generate_mineral,
    generate_flora,
    generate_fauna,
    generate_structure,
)


class JobStatus(Enum):
    """Status of a planet generation job."""

    PENDING = "pending"
    DECOMPOSING = "decomposing"
    GENERATING = "generating"
    VALIDATING = "validating"
    PACKAGING = "packaging"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class AssetResult:
    """Result of a single asset generation task."""

    asset_id: str
    category: str  # "mineral", "flora", "fauna", "structure", "texture"
    success: bool
    error: str = ""
    result_data: dict = field(default_factory=dict)


@dataclass
class PlanetJob:
    """Tracks the state of a planet generation job."""

    seed: int
    spec: PlanetSpec | None = None
    status: JobStatus = JobStatus.PENDING
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    results: list[AssetResult] = field(default_factory=list)

    @property
    def progress(self) -> float:
        """Return fraction of completed tasks (0.0 if no tasks)."""
        if self.total_tasks == 0:
            return 0.0
        return self.completed_tasks / self.total_tasks


class PlanetJobManager:
    """Orchestrates planet asset generation across all decomposers and task queues."""

    def __init__(self, use_celery: bool = False) -> None:
        self.use_celery = use_celery
        self._mineral_decomposer = MineralGenerator()
        self._flora_decomposer = FloraDecomposer()
        self._fauna_decomposer = FaunaDecomposer()
        self._structure_decomposer = StructureDecomposer()
        self._jobs: dict[int, PlanetJob] = {}

    # -- internal: decompose all categories ----------------------------------

    def _decompose_all(self, spec: PlanetSpec) -> dict[str, list]:
        """Run all decomposers and return tasks grouped by category."""
        return {
            "minerals": self._mineral_decomposer.decompose(spec),
            "flora": self._flora_decomposer.decompose(spec),
            "fauna": self._fauna_decomposer.decompose(spec),
            "structures": self._structure_decomposer.decompose(spec),
        }

    # -- public API ----------------------------------------------------------

    def decompose_planet(self, spec: PlanetSpec) -> PlanetJob:
        """Decompose a planet spec into tasks and create a tracked job.

        Creates the PlanetJob, runs all decomposers, stores the job,
        and sets status through DECOMPOSING -> GENERATING.
        """
        job = PlanetJob(seed=spec.seed, spec=spec)
        job.status = JobStatus.DECOMPOSING

        task_groups = self._decompose_all(spec)
        job.total_tasks = sum(len(tasks) for tasks in task_groups.values())

        # Store decomposed tasks on the job for later enqueue
        job._task_groups = task_groups  # type: ignore[attr-defined]

        job.status = JobStatus.GENERATING
        self._jobs[spec.seed] = job
        return job

    def get_job(self, seed: int) -> PlanetJob | None:
        """Return a tracked job by seed, or None if not found."""
        return self._jobs.get(seed)

    def get_task_counts(self, spec: PlanetSpec) -> dict[str, int]:
        """Return task counts per category without enqueuing anything."""
        task_groups = self._decompose_all(spec)
        return {category: len(tasks) for category, tasks in task_groups.items()}

    def enqueue_tasks(self, job: PlanetJob) -> list[dict]:
        """Enqueue (or run synchronously) all decomposed tasks for the job.

        If *use_celery* is True, calls ``task.delay()`` for each task;
        otherwise calls the task function directly.

        Returns a list of result dicts. Updates *job.results*,
        *completed_tasks*, and *failed_tasks*.
        """
        task_groups: dict[str, list] = getattr(job, "_task_groups", {})
        all_results: list[dict] = []

        for category, tasks in task_groups.items():
            for task_obj in tasks:
                result_dict = self._run_one(category, task_obj)
                all_results.append(result_dict)

                success = result_dict.get("success", False)
                asset_id = result_dict.get(
                    "asset_id",
                    result_dict.get("texture_id", "unknown"),
                )

                asset_result = AssetResult(
                    asset_id=asset_id,
                    category=category.rstrip("s"),  # "minerals" -> "mineral"
                    success=success,
                    error=result_dict.get("error", ""),
                    result_data=result_dict,
                )
                job.results.append(asset_result)

                if success:
                    job.completed_tasks += 1
                else:
                    job.failed_tasks += 1

        return all_results

    # -- internal: dispatch a single task ------------------------------------

    def _run_one(self, category: str, task_obj) -> dict:
        """Dispatch a single task either via Celery or synchronously."""
        try:
            if category == "minerals":
                return self._dispatch_mineral(task_obj)
            elif category == "flora":
                return self._dispatch_flora(task_obj)
            elif category == "fauna":
                return self._dispatch_fauna(task_obj)
            elif category == "structures":
                return self._dispatch_structure(task_obj)
            else:
                return {"success": False, "error": f"Unknown category: {category}"}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def _dispatch_mineral(self, task: MineralTask) -> dict:
        if self.use_celery:
            return generate_mineral.delay(
                task.biome, task.mineral_type, task.variant, task.planet_seed,
            )
        return generate_mineral(
            None,  # self (bind=True)
            task.biome,
            task.mineral_type,
            task.variant,
            task.planet_seed,
        )

    def _dispatch_flora(self, task: FloraTask) -> dict:
        if self.use_celery:
            return generate_flora.delay(
                task.biome, task.flora_type, task.variant, task.planet_seed,
                task.path.value,
            )
        return generate_flora(
            None,
            task.biome,
            task.flora_type,
            task.variant,
            task.planet_seed,
            path=task.path.value,
        )

    def _dispatch_fauna(self, task: FaunaTask) -> dict:
        if self.use_celery:
            return generate_fauna.delay(
                task.biome, task.species_name, task.size_category,
                task.planet_seed, task.hostility,
            )
        return generate_fauna(
            None,
            task.biome,
            task.species_name,
            task.size_category,
            task.planet_seed,
            hostility=task.hostility,
        )

    def _dispatch_structure(self, task: StructureTask) -> dict:
        if self.use_celery:
            return generate_structure.delay(
                task.biome, task.structure_type, task.variant, task.planet_seed,
            )
        return generate_structure(
            None,
            task.biome,
            task.structure_type,
            task.variant,
            task.planet_seed,
        )
