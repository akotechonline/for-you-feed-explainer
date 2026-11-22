"""
Scoring weights, diversity params, and filter stages extracted from xai-org/x-algorithm.

Line references point to commit 0bfc279 (15 May 2026), the version this project traces:
https://github.com/xai-org/x-algorithm/tree/0bfc279

Production weights are loaded from feature switches (see ranking_scorer.rs); their values
are not in the public release. ACTION_WEIGHTS below are illustrative defaults for the
demo, plugged into the same formula as home-mixer/scorers/weighted_scorer.rs. The
diversity decay/floor and OON factor are demo values for the same reason.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

# --- Action weights: formula from weighted_scorer.rs:44-67; weights are demo values ---
# Formula: combined = sum(P(action_i) * weight_i), then offset_score()

ACTION_WEIGHTS: Final[dict[str, float]] = {
    "favorite": 1.0,
    "reply": 2.0,
    "repost": 3.0,
    "quote": 2.5,
    "click": 0.5,
    "profile_click": 0.3,
    "photo_expand": 0.4,
    "video_view": 1.5,
    "share": 2.0,
    "share_via_dm": 1.0,
    "share_via_copy_link": 0.8,
    "dwell": 1.2,
    "quoted_click": 0.4,
    "dwell_time": 0.01,
    "follow_author": 4.0,
    "not_interested": -5.0,
    "block_author": -10.0,
    "mute_author": -8.0,
    "report": -10.0,
}

POSITIVE_ACTIONS: Final[tuple[str, ...]] = tuple(
    k for k, v in ACTION_WEIGHTS.items() if v > 0
)
NEGATIVE_ACTIONS: Final[tuple[str, ...]] = tuple(
    k for k, v in ACTION_WEIGHTS.items() if v < 0
)

WEIGHTS_SUM: Final[float] = sum(v for v in ACTION_WEIGHTS.values() if v > 0)
NEGATIVE_WEIGHTS_SUM: Final[float] = abs(sum(v for v in ACTION_WEIGHTS.values() if v < 0))
NEGATIVE_SCORES_OFFSET: Final[float] = 0.0

MIN_VIDEO_DURATION_MS: Final[int] = 3000

# --- AgeFilter threshold (params::MAX_POST_AGE; demo value) ---
MAX_POST_AGE_HOURS: Final[int] = 48

# --- Author diversity: formula from author_diversity_scorer.rs:29-30; decay/floor are demo values ---
AUTHOR_DIVERSITY_DECAY: Final[float] = 0.7
AUTHOR_DIVERSITY_FLOOR: Final[float] = 0.3

# --- Out-of-network factor: applied in oon_scorer.rs:20-22; the value is a demo value ---
OON_WEIGHT_FACTOR: Final[float] = 0.85

# --- Pre-scoring filters (home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs:274-289) ---
PRE_SCORING_FILTERS: Final[tuple[str, ...]] = (
    "DropDuplicatesFilter",
    "CoreDataHydrationFilter",
    "AgeFilter",
    "SelfTweetFilter",
    "RetweetDeduplicationFilter",
    "IneligibleSubscriptionFilter",
    "PreviouslySeenPostsFilter",
    "PreviouslySeenPostsBackupFilter",
    "PreviouslyServedPostsFilter",
    "MutedKeywordFilter",
    "AuthorSocialgraphFilter",
    "VideoFilter",
    "TopicIdsFilter",
    "NewUserTopicIdsFilter",
)

# --- Post-selection filters (phoenix_candidate_pipeline.rs:317-321) ---
POST_SELECTION_FILTERS: Final[tuple[str, ...]] = (
    "VFFilter",
    "AncillaryVFFilter",
    "DedupConversationFilter",
)

# --- Scorer pipeline order (phoenix_candidate_pipeline.rs:299-300) ---
SCORER_STAGES: Final[tuple[str, ...]] = (
    "PhoenixScorer",
    "RankingScorer",
    "VMRanker",
)


@dataclass(frozen=True)
class FilterStage:
    name: str
    description: str


FILTER_DESCRIPTIONS: Final[dict[str, str]] = {
    "DropDuplicatesFilter": "Remove duplicate post IDs",
    "CoreDataHydrationFilter": "Drop posts that failed metadata hydration",
    "AgeFilter": "Remove posts older than max age threshold",
    "SelfTweetFilter": "Remove the viewer's own posts",
    "RetweetDeduplicationFilter": "Dedupe reposts of the same original content",
    "IneligibleSubscriptionFilter": "Remove paywalled content the user cannot access",
    "PreviouslySeenPostsFilter": "Remove posts already seen (bloom filter)",
    "PreviouslySeenPostsBackupFilter": "Backup seen-post filter",
    "PreviouslyServedPostsFilter": "Remove posts served in this session",
    "MutedKeywordFilter": "Remove posts matching muted keywords",
    "AuthorSocialgraphFilter": "Remove blocked/muted authors",
    "VideoFilter": "Video eligibility rules",
    "TopicIdsFilter": "Topic targeting filter",
    "NewUserTopicIdsFilter": "Topic filter for new users",
    "VFFilter": "Visibility: spam, violence, deleted, etc.",
    "AncillaryVFFilter": "Visibility on quoted/reply ancillary posts",
    "DedupConversationFilter": "Deduplicate conversation thread branches",
}


def diversity_multiplier(position: int) -> float:
    """Same formula as author_diversity_scorer.rs:29-30."""
    decay = AUTHOR_DIVERSITY_DECAY
    floor = AUTHOR_DIVERSITY_FLOOR
    return (1.0 - floor) * (decay**position) + floor


def offset_score(combined_score: float) -> float:
    """Mirrors weighted_scorer.rs:83-90."""
    if WEIGHTS_SUM == 0.0:
        return max(combined_score, 0.0)
    if combined_score < 0:
        return (
            (combined_score + NEGATIVE_WEIGHTS_SUM)
            / WEIGHTS_SUM
            * NEGATIVE_SCORES_OFFSET
        )
    return combined_score + NEGATIVE_SCORES_OFFSET
