"""Priority lanes for the planet generation task queue.

Defines HIGH / NORMAL / LOW priority levels that control which tasks
are processed first by Celery workers.  Interactive requests (designer
mode, single-asset regeneration) use HIGH; standard batch generation
uses NORMAL; retries and background work use LOW.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Priority(Enum):
    """Task priority levels for the generation pipeline."""

    HIGH = "high"  # interactive / designer mode, single asset regeneration
    NORMAL = "normal"  # batch / factory mode, standard generation
    LOW = "low"  # retries, background tasks


QUEUE_NAMES: dict[Priority, str] = {
    Priority.HIGH: "planetgen.high",
    Priority.NORMAL: "planetgen.normal",
    Priority.LOW: "planetgen.low",
}


def get_queue_name(priority: Priority) -> str:
    """Return the Celery queue name for a given priority.

    Defaults to the NORMAL queue if the priority is not found.
    """
    return QUEUE_NAMES.get(priority, QUEUE_NAMES[Priority.NORMAL])


def get_celery_routes() -> dict:
    """Return Celery task routing configuration.

    Maps each generation task name to its default queue (NORMAL).
    """
    default_queue = QUEUE_NAMES[Priority.NORMAL]
    return {
        "planetgen.generate_mineral": {"queue": default_queue},
        "planetgen.generate_flora": {"queue": default_queue},
        "planetgen.generate_fauna": {"queue": default_queue},
        "planetgen.generate_structure": {"queue": default_queue},
        "planetgen.generate_texture": {"queue": default_queue},
    }


@dataclass
class TaskSubmission:
    """A task submission with priority information.

    Captures everything needed to enqueue a Celery task through the
    priority routing layer.
    """

    task_name: str
    args: tuple = ()
    kwargs: dict = field(default_factory=dict)
    priority: Priority = Priority.NORMAL

    @property
    def queue(self) -> str:
        """Return the Celery queue name for this submission's priority."""
        return get_queue_name(self.priority)


class PriorityRouter:
    """Collects task submissions and organises them by priority lane.

    The router acts as a staging area before tasks are dispatched to
    Celery.  Submissions can be inspected, filtered, counted, or
    cleared before actual enqueue.
    """

    def __init__(self) -> None:
        self._submissions: list[TaskSubmission] = []

    def submit(
        self,
        task_name: str,
        args: tuple = (),
        kwargs: dict | None = None,
        priority: Priority = Priority.NORMAL,
    ) -> TaskSubmission:
        """Create a TaskSubmission and add it to the internal list.

        Returns the newly created submission.
        """
        submission = TaskSubmission(
            task_name=task_name,
            args=args,
            kwargs=kwargs if kwargs is not None else {},
            priority=priority,
        )
        self._submissions.append(submission)
        return submission

    def get_pending(self, priority: Priority | None = None) -> list[TaskSubmission]:
        """Return submissions, optionally filtered by priority.

        If *priority* is ``None`` all pending submissions are returned.
        """
        if priority is None:
            return list(self._submissions)
        return [s for s in self._submissions if s.priority == priority]

    def clear(self) -> None:
        """Remove all pending submissions."""
        self._submissions.clear()

    def count_by_priority(self) -> dict[Priority, int]:
        """Return the number of submissions for each priority level."""
        counts: dict[Priority, int] = {p: 0 for p in Priority}
        for s in self._submissions:
            counts[s.priority] += 1
        return counts
