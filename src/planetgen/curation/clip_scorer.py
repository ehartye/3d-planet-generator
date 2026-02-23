"""CLIP-based scoring for concept art candidate selection.

Scores generated images against a text description using OpenCLIP and
classifies them as approve / flag / reject based on configurable thresholds.

``open_clip`` is an **optional** dependency (installed via the ``[ai]`` extra).
When it is not available the scorer degrades gracefully: every image receives
``score=0.0`` and ``decision="flag"`` so that a human reviewer is always
prompted.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class ScoreResult:
    """Result of scoring a single image against a reference text."""

    image_path: str
    score: float  # CLIP similarity in [0.0, 1.0]
    decision: Literal["approve", "flag", "reject"]
    reference_text: str


@dataclass
class ScoreThresholds:
    """Configurable thresholds for the approve / flag / reject decision."""

    approve: float = 0.75
    flag: float = 0.6


# ---------------------------------------------------------------------------
# Pure helper
# ---------------------------------------------------------------------------

def classify_score(
    score: float,
    thresholds: ScoreThresholds | None = None,
) -> str:
    """Classify a similarity *score* into ``"approve"``, ``"flag"``, or ``"reject"``."""
    if thresholds is None:
        thresholds = ScoreThresholds()
    if score >= thresholds.approve:
        return "approve"
    if score >= thresholds.flag:
        return "flag"
    return "reject"


# ---------------------------------------------------------------------------
# CLIPScorer
# ---------------------------------------------------------------------------

class CLIPScorer:
    """Score images against text descriptions using OpenCLIP.

    The heavy model is loaded lazily on first use so that importing this
    module is always cheap.
    """

    def __init__(
        self,
        model_name: str = "ViT-B-32",
        pretrained: str = "laion2b_s34b_b79k",
    ) -> None:
        self.model_name = model_name
        self.pretrained = pretrained
        self._model = None
        self._preprocess = None
        self._tokenizer = None

    # -- lazy loading -------------------------------------------------------

    def _load_model(self) -> None:
        """Attempt to load the OpenCLIP model.

        If ``open_clip`` is not installed the method silently sets
        ``self._model`` to ``None`` so callers can detect the absence.
        """
        try:
            import open_clip  # type: ignore[import-untyped]
        except ImportError:
            self._model = None
            return

        model, _, preprocess = open_clip.create_model_and_transforms(
            self.model_name,
            pretrained=self.pretrained,
        )
        model.eval()
        self._model = model
        self._preprocess = preprocess
        self._tokenizer = open_clip.get_tokenizer(self.model_name)

    def is_available(self) -> bool:
        """Return ``True`` if OpenCLIP can be imported."""
        try:
            import open_clip  # type: ignore[import-untyped]  # noqa: F401
            return True
        except ImportError:
            return False

    # -- scoring ------------------------------------------------------------

    def score_image(
        self,
        image_path: str,
        reference_text: str,
        thresholds: ScoreThresholds | None = None,
    ) -> ScoreResult:
        """Score a single *image_path* against *reference_text*.

        When OpenCLIP is unavailable the result is ``score=0.0`` with
        ``decision="flag"`` to ensure human review.
        """
        if self._model is None:
            self._load_model()

        # Graceful degradation when open_clip is missing.
        if self._model is None:
            return ScoreResult(
                image_path=image_path,
                score=0.0,
                decision="flag",
                reference_text=reference_text,
            )

        import torch
        from PIL import Image

        image = Image.open(image_path).convert("RGB")
        image_tensor = self._preprocess(image).unsqueeze(0)  # type: ignore[misc]
        text_tokens = self._tokenizer([reference_text])

        with torch.no_grad():
            image_features = self._model.encode_image(image_tensor)
            text_features = self._model.encode_text(text_tokens)

            # Normalize
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)

            # Cosine similarity → scalar in roughly [-1, 1]
            similarity = (image_features @ text_features.T).item()

        # Map from [-1, 1] to [0, 1]
        score = float((similarity + 1.0) / 2.0)
        score = max(0.0, min(1.0, score))  # clamp

        decision = classify_score(score, thresholds)
        return ScoreResult(
            image_path=image_path,
            score=score,
            decision=decision,
            reference_text=reference_text,
        )

    # -- multi-image helpers ------------------------------------------------

    def select_best(
        self,
        image_paths: list[str],
        reference_text: str,
        thresholds: ScoreThresholds | None = None,
    ) -> ScoreResult | None:
        """Return the highest-scoring result, or ``None`` if *image_paths* is empty."""
        if not image_paths:
            return None
        results = [
            self.score_image(path, reference_text, thresholds)
            for path in image_paths
        ]
        return max(results, key=lambda r: r.score)

    def rank_candidates(
        self,
        image_paths: list[str],
        reference_text: str,
        thresholds: ScoreThresholds | None = None,
    ) -> list[ScoreResult]:
        """Score all images and return them sorted by score descending."""
        results = [
            self.score_image(path, reference_text, thresholds)
            for path in image_paths
        ]
        return sorted(results, key=lambda r: r.score, reverse=True)
