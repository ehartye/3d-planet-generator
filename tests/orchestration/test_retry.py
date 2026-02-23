"""Tests for retry logic with prompt adjustment and failure tracking."""
from __future__ import annotations


# --- FailureReason enum ---


def test_failure_reason_values():
    """All FailureReason enum members have correct string values."""
    from planetgen.orchestration.retry import FailureReason

    assert FailureReason.GENERATION_ERROR.value == "generation_error"
    assert FailureReason.VALIDATION_FAILED.value == "validation_failed"
    assert FailureReason.LOW_CLIP_SCORE.value == "low_clip_score"
    assert FailureReason.TIMEOUT.value == "timeout"
    assert FailureReason.UNKNOWN.value == "unknown"


# --- RetryRecord dataclass ---


def test_retry_record_can_retry_initial():
    """A fresh record with attempt=0 can retry."""
    from planetgen.orchestration.retry import RetryRecord

    record = RetryRecord(asset_id="planet-001")
    assert record.attempt == 0
    assert record.can_retry is True


def test_retry_record_cannot_retry_exhausted():
    """A record with attempt == max_attempts cannot retry."""
    from planetgen.orchestration.retry import RetryRecord

    record = RetryRecord(asset_id="planet-001", attempt=3, max_attempts=3)
    assert record.can_retry is False


# --- adjust_prompt function ---


def test_adjust_prompt_generation_error():
    """GENERATION_ERROR prepends a simplification instruction."""
    from planetgen.orchestration.retry import FailureReason, adjust_prompt

    result = adjust_prompt("A rocky desert planet", FailureReason.GENERATION_ERROR, attempt=0)
    assert result.startswith("Simplify the design. ")
    assert result.endswith("A rocky desert planet")


def test_adjust_prompt_validation_failed():
    """VALIDATION_FAILED prepends a topology instruction."""
    from planetgen.orchestration.retry import FailureReason, adjust_prompt

    result = adjust_prompt("A gas giant with rings", FailureReason.VALIDATION_FAILED, attempt=0)
    assert result.startswith("Ensure clean topology with no floating vertices. ")
    assert result.endswith("A gas giant with rings")


def test_adjust_prompt_unknown_reason():
    """UNKNOWN reason returns the original prompt unchanged."""
    from planetgen.orchestration.retry import FailureReason, adjust_prompt

    original = "An ice planet with craters"
    result = adjust_prompt(original, FailureReason.UNKNOWN, attempt=0)
    assert result == original


def test_adjust_prompt_cycles_adjustments():
    """Different attempt numbers select different adjustments cyclically."""
    from planetgen.orchestration.retry import FailureReason, adjust_prompt

    original = "A lava planet"
    r0 = adjust_prompt(original, FailureReason.GENERATION_ERROR, attempt=0)
    r1 = adjust_prompt(original, FailureReason.GENERATION_ERROR, attempt=1)
    r2 = adjust_prompt(original, FailureReason.GENERATION_ERROR, attempt=2)

    # Attempt 0 and 1 should produce different adjustments
    assert r0 != r1
    # Attempt 2 should also differ from attempt 1
    assert r1 != r2
    # All should end with the original prompt
    assert r0.endswith(original)
    assert r1.endswith(original)
    assert r2.endswith(original)
    # Attempt 3 wraps back to attempt 0's adjustment (cycle of 3)
    r3 = adjust_prompt(original, FailureReason.GENERATION_ERROR, attempt=3)
    assert r3 == r0


# --- RetryManager ---


def test_retry_manager_record_failure_new():
    """First failure for an asset creates a record with attempt=1."""
    from planetgen.orchestration.retry import FailureReason, RetryManager

    mgr = RetryManager(max_retries=2)
    record = mgr.record_failure("planet-001", FailureReason.GENERATION_ERROR, "A rocky planet")

    assert record.asset_id == "planet-001"
    assert record.attempt == 1
    assert record.failure_reason == FailureReason.GENERATION_ERROR
    assert record.original_prompt == "A rocky planet"
    assert record.adjusted_prompt != ""


def test_retry_manager_record_failure_existing():
    """Second failure for an existing asset increments attempt to 2."""
    from planetgen.orchestration.retry import FailureReason, RetryManager

    mgr = RetryManager(max_retries=2)
    mgr.record_failure("planet-001", FailureReason.GENERATION_ERROR, "A rocky planet")
    record = mgr.record_failure("planet-001", FailureReason.LOW_CLIP_SCORE)

    assert record.attempt == 2
    assert record.failure_reason == FailureReason.LOW_CLIP_SCORE


def test_retry_manager_should_retry_true():
    """After 1 failure with max_retries=2, should_retry is True."""
    from planetgen.orchestration.retry import FailureReason, RetryManager

    mgr = RetryManager(max_retries=2)
    mgr.record_failure("planet-001", FailureReason.TIMEOUT, "A gas giant")

    assert mgr.should_retry("planet-001") is True


def test_retry_manager_should_retry_false_exhausted():
    """After 3 failures with max_retries=2, should_retry is False."""
    from planetgen.orchestration.retry import FailureReason, RetryManager

    mgr = RetryManager(max_retries=2)
    mgr.record_failure("planet-001", FailureReason.GENERATION_ERROR, "A gas giant")
    mgr.record_failure("planet-001", FailureReason.GENERATION_ERROR)
    mgr.record_failure("planet-001", FailureReason.GENERATION_ERROR)

    assert mgr.should_retry("planet-001") is False


def test_retry_manager_should_retry_false_unknown():
    """An unknown asset_id returns False for should_retry."""
    from planetgen.orchestration.retry import RetryManager

    mgr = RetryManager()
    assert mgr.should_retry("nonexistent-asset") is False


def test_retry_manager_get_retry_priority():
    """Retry priority is always LOW."""
    from planetgen.orchestration.priorities import Priority
    from planetgen.orchestration.retry import RetryManager

    mgr = RetryManager()
    assert mgr.get_retry_priority() == Priority.LOW


def test_retry_manager_get_retry_stats():
    """get_retry_stats returns correct total, retriable, and exhausted counts."""
    from planetgen.orchestration.retry import FailureReason, RetryManager

    mgr = RetryManager(max_retries=2)

    # Record failures for 3 assets
    mgr.record_failure("planet-001", FailureReason.GENERATION_ERROR, "A rocky planet")
    mgr.record_failure("planet-002", FailureReason.TIMEOUT, "A gas giant")
    mgr.record_failure("planet-003", FailureReason.LOW_CLIP_SCORE, "An ice world")

    # Exhaust planet-003
    mgr.record_failure("planet-003", FailureReason.LOW_CLIP_SCORE)
    mgr.record_failure("planet-003", FailureReason.LOW_CLIP_SCORE)

    stats = mgr.get_retry_stats()
    assert stats["total"] == 3
    assert stats["retriable"] == 2
    assert stats["exhausted"] == 1
