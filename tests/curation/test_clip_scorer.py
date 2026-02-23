"""Tests for CLIP-based concept art scoring and selection."""

from __future__ import annotations

import pytest

from planetgen.curation.clip_scorer import (
    CLIPScorer,
    ScoreResult,
    ScoreThresholds,
    classify_score,
)


# ---------------------------------------------------------------------------
# ScoreThresholds defaults
# ---------------------------------------------------------------------------

def test_score_thresholds_defaults():
    thresholds = ScoreThresholds()
    assert thresholds.approve == 0.75
    assert thresholds.flag == 0.6


# ---------------------------------------------------------------------------
# classify_score
# ---------------------------------------------------------------------------

def test_classify_score_approve():
    assert classify_score(0.8) == "approve"


def test_classify_score_flag():
    assert classify_score(0.65) == "flag"


def test_classify_score_reject():
    assert classify_score(0.4) == "reject"


def test_classify_score_boundary_approve():
    assert classify_score(0.75) == "approve"


def test_classify_score_boundary_flag():
    assert classify_score(0.6) == "flag"


def test_classify_score_custom_thresholds():
    custom = ScoreThresholds(approve=0.9, flag=0.7)
    assert classify_score(0.95, custom) == "approve"
    assert classify_score(0.9, custom) == "approve"
    assert classify_score(0.85, custom) == "flag"
    assert classify_score(0.7, custom) == "flag"
    assert classify_score(0.5, custom) == "reject"


# ---------------------------------------------------------------------------
# CLIPScorer – graceful degradation when open_clip is not installed
# ---------------------------------------------------------------------------

def test_scorer_unavailable_returns_flag(monkeypatch):
    """When open_clip is not installed, score_image returns score=0.0, decision='flag'."""
    scorer = CLIPScorer()

    # Force open_clip to appear unavailable by making the import raise
    import builtins
    real_import = builtins.__import__

    def _mock_import(name, *args, **kwargs):
        if name == "open_clip":
            raise ImportError("mocked: open_clip not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _mock_import)

    result = scorer.score_image("fake.png", "a creature")
    assert result.score == 0.0
    assert result.decision == "flag"
    assert result.image_path == "fake.png"
    assert result.reference_text == "a creature"


# ---------------------------------------------------------------------------
# select_best
# ---------------------------------------------------------------------------

def test_select_best_returns_highest():
    scorer = CLIPScorer()
    scores = iter([
        ScoreResult(image_path="a.png", score=0.5, decision="reject", reference_text="test"),
        ScoreResult(image_path="b.png", score=0.8, decision="approve", reference_text="test"),
        ScoreResult(image_path="c.png", score=0.65, decision="flag", reference_text="test"),
    ])
    scorer.score_image = lambda path, text, thresholds=None: next(scores)

    best = scorer.select_best(["a.png", "b.png", "c.png"], "test")
    assert best is not None
    assert best.image_path == "b.png"
    assert best.score == 0.8


def test_select_best_empty_list():
    scorer = CLIPScorer()
    result = scorer.select_best([], "test")
    assert result is None


# ---------------------------------------------------------------------------
# rank_candidates
# ---------------------------------------------------------------------------

def test_rank_candidates_sorted():
    scorer = CLIPScorer()
    scores = iter([
        ScoreResult(image_path="a.png", score=0.5, decision="reject", reference_text="test"),
        ScoreResult(image_path="b.png", score=0.8, decision="approve", reference_text="test"),
        ScoreResult(image_path="c.png", score=0.65, decision="flag", reference_text="test"),
    ])
    scorer.score_image = lambda path, text, thresholds=None: next(scores)

    ranked = scorer.rank_candidates(["a.png", "b.png", "c.png"], "test")
    assert len(ranked) == 3
    assert ranked[0].score == 0.8
    assert ranked[1].score == 0.65
    assert ranked[2].score == 0.5
    assert ranked[0].image_path == "b.png"
    assert ranked[1].image_path == "c.png"
    assert ranked[2].image_path == "a.png"
