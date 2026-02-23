"""Retry logic with prompt adjustment for failed planet asset generation.

When AI generation fails (bad 3D model, rejected by validation, low CLIP
score, timeout), the pipeline retries with adjusted prompts.  Retries are
demoted to LOW priority and capped at a configurable maximum (default 2
retries, i.e. 3 total attempts including the original).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from planetgen.orchestration.priorities import Priority


class FailureReason(Enum):
    """Categorises why an asset generation attempt failed."""

    GENERATION_ERROR = "generation_error"  # 3D generation backend failed
    VALIDATION_FAILED = "validation_failed"  # geometry/UV/texture checks failed
    LOW_CLIP_SCORE = "low_clip_score"  # CLIP score below threshold
    TIMEOUT = "timeout"  # generation timed out
    UNKNOWN = "unknown"


@dataclass
class RetryRecord:
    """Tracks retry state for a single asset.

    *attempt* starts at 0 (no failures yet) and is incremented each time
    :class:`RetryManager` records a failure.  The asset is eligible for
    retry as long as ``attempt < max_attempts``.
    """

    asset_id: str
    attempt: int = 0
    max_attempts: int = 3  # initial attempt + 2 retries
    failure_reason: FailureReason = FailureReason.UNKNOWN
    original_prompt: str = ""
    adjusted_prompt: str = ""

    @property
    def can_retry(self) -> bool:
        """Return ``True`` if there are remaining retry attempts."""
        return self.attempt < self.max_attempts


# ---------------------------------------------------------------------------
# Prompt adjustment strategies keyed by failure reason
# ---------------------------------------------------------------------------

PROMPT_ADJUSTMENTS: dict[FailureReason, list[str]] = {
    FailureReason.GENERATION_ERROR: [
        "Simplify the design. ",
        "Use clean geometric shapes. ",
        "Reduce detail complexity. ",
    ],
    FailureReason.VALIDATION_FAILED: [
        "Ensure clean topology with no floating vertices. ",
        "Create a single solid mesh. ",
        "Avoid thin or intersecting geometry. ",
    ],
    FailureReason.LOW_CLIP_SCORE: [
        "Make the design more distinctive and recognizable. ",
        "Emphasize the key visual features. ",
        "Increase contrast and visual clarity. ",
    ],
    FailureReason.TIMEOUT: [
        "Create a simpler version. ",
        "Reduce polygon complexity. ",
    ],
}


def adjust_prompt(original: str, reason: FailureReason, attempt: int) -> str:
    """Return *original* with a failure-specific prefix prepended.

    The prefix is selected from :data:`PROMPT_ADJUSTMENTS` using
    ``attempt % len(adjustments)`` so that successive retries cycle
    through different strategies.  If *reason* has no registered
    adjustments the original prompt is returned unchanged.
    """
    adjustments = PROMPT_ADJUSTMENTS.get(reason)
    if not adjustments:
        return original
    prefix = adjustments[attempt % len(adjustments)]
    return prefix + original


# ---------------------------------------------------------------------------
# Retry manager
# ---------------------------------------------------------------------------


class RetryManager:
    """Tracks failures and manages retry attempts for asset generation.

    Parameters
    ----------
    max_retries:
        Maximum number of *retries* (not total attempts).  With the
        default of 2, each asset gets up to 3 total attempts (1 initial
        + 2 retries).
    """

    def __init__(self, max_retries: int = 2) -> None:
        self.max_retries = max_retries
        self._records: dict[str, RetryRecord] = {}

    # -- recording failures --------------------------------------------------

    def record_failure(
        self,
        asset_id: str,
        reason: FailureReason,
        original_prompt: str = "",
    ) -> RetryRecord:
        """Record a generation failure for *asset_id*.

        On the first failure a new :class:`RetryRecord` is created with
        ``attempt=1``.  Subsequent calls increment the attempt counter.
        The prompt is adjusted according to the failure *reason*.
        """
        if asset_id not in self._records:
            record = RetryRecord(
                asset_id=asset_id,
                attempt=1,
                max_attempts=self.max_retries + 1,  # initial + retries
                failure_reason=reason,
                original_prompt=original_prompt,
            )
            self._records[asset_id] = record
        else:
            record = self._records[asset_id]
            record.attempt += 1
            record.failure_reason = reason
            if original_prompt:
                record.original_prompt = original_prompt

        record.adjusted_prompt = adjust_prompt(
            record.original_prompt, reason, record.attempt - 1
        )
        return record

    # -- querying state ------------------------------------------------------

    def should_retry(self, asset_id: str) -> bool:
        """Return ``True`` if *asset_id* is tracked and still has retries."""
        record = self._records.get(asset_id)
        return record is not None and record.can_retry

    def get_retry_priority(self) -> Priority:
        """Return the queue priority for retry tasks (always LOW)."""
        return Priority.LOW

    def get_adjusted_prompt(self, asset_id: str) -> str:
        """Return the adjusted prompt for *asset_id*, or ``""`` if unknown."""
        record = self._records.get(asset_id)
        return record.adjusted_prompt if record else ""

    def get_record(self, asset_id: str) -> RetryRecord | None:
        """Return the :class:`RetryRecord` for *asset_id*, or ``None``."""
        return self._records.get(asset_id)

    def get_retry_stats(self) -> dict:
        """Return aggregate retry statistics.

        Returns a dict with keys:

        * ``total`` -- number of tracked assets
        * ``retriable`` -- assets that can still be retried
        * ``exhausted`` -- assets that have used all attempts
        """
        total = len(self._records)
        exhausted = sum(
            1 for r in self._records.values() if not r.can_retry
        )
        return {
            "total": total,
            "retriable": total - exhausted,
            "exhausted": exhausted,
        }
