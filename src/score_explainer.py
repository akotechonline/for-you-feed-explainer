"""Weighted scoring, author diversity, and counterfactual re-ranking."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from src.extract_config import (
    ACTION_WEIGHTS,
    MIN_VIDEO_DURATION_MS,
    OON_WEIGHT_FACTOR,
    diversity_multiplier,
    offset_score,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "synthetic"


@dataclass
class ScoredPost:
    post_id: int
    author_id: int
    author_handle: str
    text: str
    source: str
    in_network: bool
    predictions: dict[str, float]
    weighted_score: float
    diversity_multiplier: float
    score_after_diversity: float
    final_score: float
    rank: int = 0
    contributions: list[dict[str, Any]] = field(default_factory=list)
    removed_by_filter: str | None = None


def _vqv_weight(video_duration_ms: int | None) -> float:
    if video_duration_ms is not None and video_duration_ms > MIN_VIDEO_DURATION_MS:
        return ACTION_WEIGHTS["video_view"]
    return 0.0


def compute_contributions(
    predictions: dict[str, float],
    weights: dict[str, float] | None = None,
    video_duration_ms: int | None = None,
) -> tuple[list[dict[str, Any]], float]:
    w = weights or ACTION_WEIGHTS
    rows: list[dict[str, Any]] = []
    total = 0.0

    for action, weight in w.items():
        if action == "video_view":
            effective_weight = _vqv_weight(video_duration_ms)
            prob = predictions.get("video_view", 0.0) if effective_weight else 0.0
        else:
            effective_weight = weight
            prob = predictions.get(action, 0.0)

        product = prob * effective_weight
        total += product
        rows.append(
            {
                "action": action,
                "probability": prob,
                "weight": effective_weight,
                "contribution": product,
                "sign": "positive" if effective_weight > 0 else "negative",
            }
        )

    return rows, offset_score(total)


def apply_author_diversity(scored: list[ScoredPost]) -> list[ScoredPost]:
    """Process in score order; assign diversity multiplier per author occurrence."""
    ordered = sorted(scored, key=lambda p: p.weighted_score, reverse=True)
    author_positions: dict[int, int] = {}

    for post in ordered:
        pos = author_positions.get(post.author_id, 0)
        mult = diversity_multiplier(pos)
        author_positions[post.author_id] = pos + 1
        post.diversity_multiplier = mult
        post.score_after_diversity = post.weighted_score * mult

    for post in scored:
        if not post.in_network:
            post.final_score = post.score_after_diversity * OON_WEIGHT_FACTOR
        else:
            post.final_score = post.score_after_diversity

    return scored


def simulate_filter_funnel(
    candidates: list[dict[str, Any]],
    user: dict[str, Any],
) -> pd.DataFrame:
    """Simulate how many candidates each filter stage would remove."""
    from src.extract_config import FILTER_DESCRIPTIONS, POST_SELECTION_FILTERS, PRE_SCORING_FILTERS

    remaining = list(candidates)
    rows: list[dict[str, Any]] = []
    stage = "initial"
    rows.append(
        {
            "stage": stage,
            "filter": "(all candidates)",
            "remaining": len(remaining),
            "removed": 0,
            "description": "Candidates from Thunder + Phoenix sources",
        }
    )

    def remove_matching(flag_key: str | None, filter_name: str, desc: str) -> None:
        nonlocal remaining
        before = len(remaining)
        if flag_key:
            remaining = [c for c in remaining if not c.get("filter_flags", {}).get(flag_key)]
        rows.append(
            {
                "stage": "pre_scoring",
                "filter": filter_name,
                "remaining": len(remaining),
                "removed": before - len(remaining),
                "description": desc,
            }
        )

    for fname in PRE_SCORING_FILTERS:
        desc = FILTER_DESCRIPTIONS.get(fname, "")
        if fname == "SelfTweetFilter":
            remove_matching("self_post", fname, desc)
        elif fname == "PreviouslySeenPostsFilter":
            remove_matching("previously_seen", fname, desc)
        elif fname == "PreviouslyServedPostsFilter":
            remove_matching("previously_served", fname, desc)
        elif fname == "MutedKeywordFilter":
            remove_matching("muted_keyword", fname, desc)
        else:
            rows.append(
                {
                    "stage": "pre_scoring",
                    "filter": fname,
                    "remaining": len(remaining),
                    "removed": 0,
                    "description": desc + " (no removals in synthetic set)",
                }
            )

    for fname in POST_SELECTION_FILTERS:
        desc = FILTER_DESCRIPTIONS.get(fname, "")
        before = len(remaining)
        if fname == "VFFilter":
            remaining = [c for c in remaining if not c.get("filter_flags", {}).get("vf_spam")]
        rows.append(
            {
                "stage": "post_selection",
                "filter": fname,
                "remaining": len(remaining),
                "removed": before - len(remaining),
                "description": desc,
            }
        )

    return pd.DataFrame(rows)


def rank_candidates(
    candidates: list[dict[str, Any]],
    weight_overrides: dict[str, float] | None = None,
    top_k: int = 10,
) -> list[ScoredPost]:
    weights = {**ACTION_WEIGHTS, **(weight_overrides or {})}
    scored: list[ScoredPost] = []

    for c in candidates:
        flags = c.get("filter_flags", {})
        removed = None
        if flags.get("self_post"):
            removed = "SelfTweetFilter"
        elif flags.get("previously_seen"):
            removed = "PreviouslySeenPostsFilter"
        elif flags.get("previously_served"):
            removed = "PreviouslyServedPostsFilter"
        elif flags.get("muted_keyword"):
            removed = "MutedKeywordFilter"
        elif flags.get("vf_spam"):
            removed = "VFFilter"

        contribs, wscore = compute_contributions(
            c["predictions"],
            weights=weights,
            video_duration_ms=c.get("video_duration_ms"),
        )

        scored.append(
            ScoredPost(
                post_id=c["post_id"],
                author_id=c["author_id"],
                author_handle=c["author_handle"],
                text=c["text"],
                source=c["source"],
                in_network=c["in_network"],
                predictions=c["predictions"],
                weighted_score=wscore,
                diversity_multiplier=1.0,
                score_after_diversity=wscore,
                final_score=wscore,
                contributions=contribs,
                removed_by_filter=removed,
            )
        )

    eligible = [p for p in scored if p.removed_by_filter is None]
    apply_author_diversity(eligible)

    eligible.sort(key=lambda p: p.final_score, reverse=True)
    for i, p in enumerate(eligible[:top_k], start=1):
        p.rank = i

    removed = [p for p in scored if p.removed_by_filter is not None]
    return eligible[:top_k] + removed


def load_fixtures() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    with open(DATA_DIR / "user.json", encoding="utf-8") as f:
        user = json.load(f)
    with open(DATA_DIR / "candidates.json", encoding="utf-8") as f:
        data = json.load(f)
    return user, data["candidates"]


def contributions_dataframe(post: ScoredPost) -> pd.DataFrame:
    df = pd.DataFrame(post.contributions)
    df = df.sort_values("contribution", key=abs, ascending=False)
    return df
