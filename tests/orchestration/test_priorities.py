"""Tests for priority lanes: HIGH / NORMAL / LOW queues and task routing."""
from __future__ import annotations

import pytest


# --- Priority enum ---


def test_priority_values():
    """HIGH, NORMAL, LOW have correct string values."""
    from planetgen.orchestration.priorities import Priority

    assert Priority.HIGH.value == "high"
    assert Priority.NORMAL.value == "normal"
    assert Priority.LOW.value == "low"


# --- QUEUE_NAMES mapping ---


def test_queue_names_all_priorities():
    """Every Priority member has a corresponding queue name."""
    from planetgen.orchestration.priorities import Priority, QUEUE_NAMES

    for p in Priority:
        assert p in QUEUE_NAMES, f"Missing queue name for {p}"
        assert isinstance(QUEUE_NAMES[p], str)
        assert QUEUE_NAMES[p].startswith("planetgen.")


# --- get_queue_name ---


def test_get_queue_name_normal():
    """NORMAL priority maps to 'planetgen.normal'."""
    from planetgen.orchestration.priorities import Priority, get_queue_name

    assert get_queue_name(Priority.NORMAL) == "planetgen.normal"


def test_get_queue_name_high():
    """HIGH priority maps to 'planetgen.high'."""
    from planetgen.orchestration.priorities import Priority, get_queue_name

    assert get_queue_name(Priority.HIGH) == "planetgen.high"


# --- get_celery_routes ---


def test_get_celery_routes_all_tasks():
    """All five generation task names are present in the route config."""
    from planetgen.orchestration.priorities import get_celery_routes

    routes = get_celery_routes()
    expected_tasks = [
        "planetgen.generate_mineral",
        "planetgen.generate_flora",
        "planetgen.generate_fauna",
        "planetgen.generate_structure",
        "planetgen.generate_texture",
    ]
    for task_name in expected_tasks:
        assert task_name in routes, f"Missing route for {task_name}"
        assert "queue" in routes[task_name]
        assert routes[task_name]["queue"] == "planetgen.normal"


# --- TaskSubmission dataclass ---


def test_task_submission_queue_property():
    """TaskSubmission.queue returns the correct queue for its priority."""
    from planetgen.orchestration.priorities import Priority, TaskSubmission

    sub_high = TaskSubmission(task_name="planetgen.generate_mineral", priority=Priority.HIGH)
    assert sub_high.queue == "planetgen.high"

    sub_normal = TaskSubmission(task_name="planetgen.generate_flora")
    assert sub_normal.queue == "planetgen.normal"

    sub_low = TaskSubmission(task_name="planetgen.generate_fauna", priority=Priority.LOW)
    assert sub_low.queue == "planetgen.low"


# --- PriorityRouter ---


def test_priority_router_submit():
    """submit() creates a TaskSubmission and adds it to the internal list."""
    from planetgen.orchestration.priorities import Priority, PriorityRouter

    router = PriorityRouter()
    submission = router.submit("planetgen.generate_mineral", args=(1, 2), priority=Priority.HIGH)

    assert submission.task_name == "planetgen.generate_mineral"
    assert submission.args == (1, 2)
    assert submission.priority == Priority.HIGH
    assert len(router.get_pending()) == 1


def test_priority_router_get_pending_filtered():
    """get_pending(priority) returns only submissions matching that priority."""
    from planetgen.orchestration.priorities import Priority, PriorityRouter

    router = PriorityRouter()
    router.submit("task_a", priority=Priority.HIGH)
    router.submit("task_b", priority=Priority.NORMAL)
    router.submit("task_c", priority=Priority.LOW)
    router.submit("task_d", priority=Priority.HIGH)

    high_tasks = router.get_pending(Priority.HIGH)
    assert len(high_tasks) == 2
    assert all(s.priority == Priority.HIGH for s in high_tasks)

    low_tasks = router.get_pending(Priority.LOW)
    assert len(low_tasks) == 1
    assert low_tasks[0].task_name == "task_c"


def test_priority_router_get_pending_all():
    """get_pending() with no filter returns all submissions."""
    from planetgen.orchestration.priorities import Priority, PriorityRouter

    router = PriorityRouter()
    router.submit("task_a", priority=Priority.HIGH)
    router.submit("task_b", priority=Priority.NORMAL)
    router.submit("task_c", priority=Priority.LOW)

    all_tasks = router.get_pending()
    assert len(all_tasks) == 3


def test_priority_router_count_by_priority():
    """count_by_priority() returns correct counts per priority level."""
    from planetgen.orchestration.priorities import Priority, PriorityRouter

    router = PriorityRouter()
    router.submit("task_a", priority=Priority.HIGH)
    router.submit("task_b", priority=Priority.HIGH)
    router.submit("task_c", priority=Priority.NORMAL)
    router.submit("task_d", priority=Priority.LOW)
    router.submit("task_e", priority=Priority.LOW)
    router.submit("task_f", priority=Priority.LOW)

    counts = router.count_by_priority()
    assert counts[Priority.HIGH] == 2
    assert counts[Priority.NORMAL] == 1
    assert counts[Priority.LOW] == 3


def test_priority_router_clear():
    """clear() removes all submissions."""
    from planetgen.orchestration.priorities import Priority, PriorityRouter

    router = PriorityRouter()
    router.submit("task_a", priority=Priority.HIGH)
    router.submit("task_b", priority=Priority.NORMAL)
    assert len(router.get_pending()) == 2

    router.clear()
    assert len(router.get_pending()) == 0
