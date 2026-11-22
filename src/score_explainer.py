"""The For You ranking steps from Home Mixer, reimplemented on synthetic data.

Order of operations (same as phoenix_candidate_pipeline.rs):

1. Pre-scoring filters remove ineligible candidates.
2. WeightedScorer: sum of P(action) x weight, then offset_score().
3. AuthorDiversityScorer: repeated authors are attenuated, in weighted-score order.
4. OONScorer: out-of-network posts are multiplied by OON_WEIGHT_FACTOR.
5. TopKScoreSelector: sort by final score, keep the top K.
6. Post-selection filters (visibility) run on the selected posts only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from src.extract_config import (
    ACTION_WEIGHTS,
    FILTER_DESCRIPTIONS,
    MAX_POST_AGE_HOURS,
    MIN_VIDEO_DURATION_MS,
    OON_WEIGHT_FACTOR,
    POST_SELECTION_FILTERS,
    PRE_SCORING_FILTERS,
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
    weighted_score: float = 0.0
    raw_weighted_sum: float = 0.0
    diversity_multiplier: float = 1.0
    score_after_diversity: float = 0.0
    oon_multiplier: float = 1.0
    final_score: float = 0.0
    rank: int = 0
    contributions: list[dict[str, Any]] = field(default_factory=list)
    removed_by_filter: str | None = None
    removed_stage: str | None = None


@dataclass
class FeedResult:
    feed: list[ScoredPost]                 # what the user sees, in order
    scored: list[ScoredPost]               # every post that reached scoring
    removed: list[ScoredPost]              # filtered out, before or after selection
    funnel: pd.DataFrame                   # candidates remaining after each filter
    top_k: int


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _vqv_weight(video_duration_ms: int | None, weight: float) -> float:
    """Video views only count for videos longer than MIN_VIDEO_DURATION_MS."""
    if video_duration_ms is not None and video_duration_ms > MIN_VIDEO_DURATION_MS:
        return weight
    return 0.0


def compute_contributions(
    predictions: dict[str, float],
    weights: dict[str, float] | None = None,
    video_duration_ms: int | None = None,
) -> tuple[list[dict[str, Any]], float, float]:
    """Return (per-action rows, raw weighted sum, offset score)."""
    w = weights or ACTION_WEIGHTS
    rows: list[dict[str, Any]] = []
    total = 0.0

    for action, weight in w.items():
        effective_weight = _vqv_weight(video_duration_ms, weight) if action == "video_view" else weight
        prob = predictions.get(action, 0.0)
        product = prob * effective_weight
        total += product
        rows.append(
            {
                "action": action,
                "probability": prob,
                "weight": effective_weight,
                "contribution": product,
                "sign": "positive" if effective_weight > 0 else ("negative" if effective_weight < 0 else "zero"),
            }
        )

    return rows, total, offset_score(total)


def apply_author_diversity(posts: list[ScoredPost]) -> None:
    """Walk posts in weighted-score order; the n-th post by an author gets multiplier(n)."""
    seen: dict[int, int] = {}
    for post in sorted(posts, key=lambda p: p.weighted_score, reverse=True):
        position = seen.get(post.author_id, 0)
        seen[post.author_id] = position + 1
        post.diversity_multiplier = diversity_multiplier(position)
        post.score_after_diversity = post.weighted_score * post.diversity_multiplier


def apply_oon(posts: list[ScoredPost]) -> None:
    for post in posts:
        post.oon_multiplier = 1.0 if post.in_network else OON_WEIGHT_FACTOR
        post.final_score = post.score_after_diversity * post.oon_multiplier


# ---------------------------------------------------------------------------
# Filters: driven by the user's profile, like the production filters
# ---------------------------------------------------------------------------

def pre_scoring_reason(candidate: dict[str, Any], user: dict[str, Any], seen_ids: set[int]) -> str | None:
    """Name of the first pre-scoring filter that removes this candidate, or None."""
    text = candidate.get("text", "").lower()
    checks = {
        "DropDuplicatesFilter": candidate["post_id"] in seen_ids,
        "AgeFilter": candidate.get("age_hours", 0) > MAX_POST_AGE_HOURS,
        "SelfTweetFilter": candidate["author_id"] == user["user_id"],
        "PreviouslySeenPostsFilter": candidate["post_id"] in user.get("seen_post_ids", []),
        "PreviouslyServedPostsFilter": candidate["post_id"] in user.get("served_post_ids", []),
        "MutedKeywordFilter": any(k.lower() in text for k in user.get("muted_keywords", [])),
        "AuthorSocialgraphFilter": candidate["author_id"] in user.get("blocked_author_ids", []),
    }
    for name in PRE_SCORING_FILTERS:
        if checks.get(name):
            return name
    return None


def post_selection_reason(candidate: dict[str, Any]) -> str | None:
    if candidate.get("filter_flags", {}).get("vf_spam"):
        return "VFFilter"
    return None


# ---------------------------------------------------------------------------
# The whole pipeline
# ---------------------------------------------------------------------------

def run_feed(
    candidates: list[dict[str, Any]],
    user: dict[str, Any],
    weight_overrides: dict[str, float] | None = None,
    top_k: int = 7,
) -> FeedResult:
    weights = {**ACTION_WEIGHTS, **(weight_overrides or {})}
    by_id = {c["post_id"]: c for c in candidates}

    def make_post(c: dict[str, Any]) -> ScoredPost:
        return ScoredPost(
            post_id=c["post_id"], author_id=c["author_id"], author_handle=c["author_handle"],
            text=c["text"], source=c["source"], in_network=c["in_network"], predictions=c["predictions"],
        )

    # 1. Pre-scoring filters
    survivors: list[dict[str, Any]] = []
    removed: list[ScoredPost] = []
    seen_ids: set[int] = set()
    removed_by: dict[str, int] = {}
    for c in candidates:
        reason = pre_scoring_reason(c, user, seen_ids)
        seen_ids.add(c["post_id"])
        if reason:
            post = make_post(c)
            post.removed_by_filter, post.removed_stage = reason, "pre_scoring"
            removed.append(post)
            removed_by[reason] = removed_by.get(reason, 0) + 1
        else:
            survivors.append(c)

    # 2-4. Score, diversify, out-of-network adjustment
    scored: list[ScoredPost] = []
    for c in survivors:
        post = make_post(c)
        post.contributions, post.raw_weighted_sum, post.weighted_score = compute_contributions(
            c["predictions"], weights=weights, video_duration_ms=c.get("video_duration_ms")
        )
        scored.append(post)
    apply_author_diversity(scored)
    apply_oon(scored)

    # 5. Top-K selection
    ranked = sorted(scored, key=lambda p: p.final_score, reverse=True)
    selected = ranked[:top_k]

    # 6. Post-selection filters run only on what was selected
    feed: list[ScoredPost] = []
    for post in selected:
        reason = post_selection_reason(by_id[post.post_id])
        if reason:
            post.removed_by_filter, post.removed_stage = reason, "post_selection"
            removed.append(post)
            removed_by[reason] = removed_by.get(reason, 0) + 1
        else:
            feed.append(post)
    for i, post in enumerate(feed, start=1):
        post.rank = i

    return FeedResult(
        feed=feed, scored=scored, removed=removed,
        funnel=_funnel(len(candidates), len(survivors), len(selected), removed_by), top_k=top_k,
    )


def _funnel(n_candidates: int, n_survivors: int, n_selected: int, removed_by: dict[str, int]) -> pd.DataFrame:
    rows = [{"stage": "sourcing", "step": "Candidates (Thunder + Phoenix)", "removed": 0,
             "remaining": n_candidates, "description": "In-network and out-of-network posts"}]
    remaining = n_candidates
    for name in PRE_SCORING_FILTERS:
        n = removed_by.get(name, 0)
        remaining -= n
        rows.append({"stage": "pre_scoring", "step": name, "removed": n, "remaining": remaining,
                     "description": FILTER_DESCRIPTIONS.get(name, "")})
    assert remaining == n_survivors
    rows.append({"stage": "selection", "step": "TopKScoreSelector", "removed": n_survivors - n_selected,
                 "remaining": n_selected, "description": "Keep the K highest final scores"})
    remaining = n_selected
    for name in POST_SELECTION_FILTERS:
        n = removed_by.get(name, 0)
        remaining -= n
        rows.append({"stage": "post_selection", "step": name, "removed": n, "remaining": remaining,
                     "description": FILTER_DESCRIPTIONS.get(name, "")})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# What-if analysis
# ---------------------------------------------------------------------------

def sensitivity(
    candidates: list[dict[str, Any]],
    user: dict[str, Any],
    factor: float = 2.0,
    top_k: int = 7,
) -> pd.DataFrame:
    """Rank change of each feed post when one action weight is multiplied by `factor`.

    Positive values mean the post moved up. Posts that drop out of the feed get
    rank top_k + 1 so the move is still visible.
    """
    base = {p.post_id: p for p in run_feed(candidates, user, top_k=top_k).feed}
    out_rank = top_k + 1
    rows = []
    for action, weight in ACTION_WEIGHTS.items():
        changed = {p.post_id: p.rank for p in run_feed(candidates, user, {action: weight * factor}, top_k).feed}
        for pid, post in base.items():
            rows.append({
                "action": action,
                "post": f"{post.author_handle} ({pid})",
                "base_rank": post.rank,
                "rank_change": post.rank - changed.get(pid, out_rank),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_fixtures() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    with open(DATA_DIR / "user.json", encoding="utf-8") as f:
        user = json.load(f)
    with open(DATA_DIR / "candidates.json", encoding="utf-8") as f:
        data = json.load(f)
    return user, data["candidates"]


def contributions_dataframe(post: ScoredPost) -> pd.DataFrame:
    df = pd.DataFrame(post.contributions)
    return df.sort_values("contribution", key=abs, ascending=False)


def score_steps(post: ScoredPost) -> pd.DataFrame:
    """The journey of one post's score, for a waterfall chart."""
    pos = sum(r["contribution"] for r in post.contributions if r["contribution"] > 0)
    neg = sum(r["contribution"] for r in post.contributions if r["contribution"] < 0)
    after_offset = post.weighted_score
    after_div = post.score_after_diversity
    return pd.DataFrame([
        {"step": "Positive signals", "measure": "relative", "value": pos},
        {"step": "Negative signals", "measure": "relative", "value": neg},
        {"step": "Offset (negatives floored)", "measure": "relative", "value": after_offset - (pos + neg)},
        {"step": "Weighted score", "measure": "total", "value": after_offset},
        {"step": "Author diversity", "measure": "relative", "value": after_div - after_offset},
        {"step": "Out-of-network", "measure": "relative", "value": post.final_score - after_div},
        {"step": "Final score", "measure": "total", "value": post.final_score},
    ])
