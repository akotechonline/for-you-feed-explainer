"""Tests for the scoring steps, checked against hand-calculated values."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.extract_config import (  # noqa: E402
    ACTION_WEIGHTS,
    AUTHOR_DIVERSITY_FLOOR,
    OON_WEIGHT_FACTOR,
    diversity_multiplier,
    offset_score,
)
from src.score_explainer import compute_contributions, load_fixtures, run_feed, sensitivity  # noqa: E402


@pytest.fixture(scope="module")
def fixtures():
    return load_fixtures()


@pytest.fixture(scope="module")
def result(fixtures):
    user, candidates = fixtures
    return run_feed(candidates, user, top_k=7)


def test_diversity_multiplier_formula():
    assert diversity_multiplier(0) == pytest.approx(1.0)
    assert diversity_multiplier(1) == pytest.approx(0.79)      # 0.7 * 0.7 + 0.3
    assert diversity_multiplier(2) == pytest.approx(0.643)     # 0.7 * 0.49 + 0.3
    assert diversity_multiplier(50) == pytest.approx(AUTHOR_DIVERSITY_FLOOR, abs=1e-6)


def test_negative_totals_are_floored():
    assert offset_score(-3.0) == 0.0
    assert offset_score(2.5) == 2.5


def test_video_weight_only_counts_for_long_videos():
    preds = {"video_view": 1.0}
    weights = {"video_view": ACTION_WEIGHTS["video_view"]}
    assert compute_contributions(preds, weights, video_duration_ms=45_000)[1] == pytest.approx(1.5)
    assert compute_contributions(preds, weights, video_duration_ms=2_000)[1] == 0.0
    assert compute_contributions(preds, weights, video_duration_ms=None)[1] == 0.0


def test_weighted_score_matches_hand_calculation(result):
    top = result.feed[0]
    assert top.post_id == 5004
    expected = sum(top.predictions.get(a, 0.0) * w for a, w in ACTION_WEIGHTS.items())  # 45 s video, so video counts
    assert top.weighted_score == pytest.approx(expected)
    assert top.final_score == pytest.approx(expected * OON_WEIGHT_FACTOR)  # out-of-network


def test_each_filter_removes_the_right_post(result):
    removed = {(p.post_id, p.removed_by_filter) for p in result.removed}
    assert removed == {
        (5006, "DropDuplicatesFilter"),
        (5015, "AgeFilter"),
        (5010, "SelfTweetFilter"),
        (5008, "PreviouslySeenPostsFilter"),
        (5009, "PreviouslyServedPostsFilter"),
        (5011, "MutedKeywordFilter"),
        (5013, "AuthorSocialgraphFilter"),
        (5014, "VFFilter"),
    }


def test_visibility_filter_runs_after_selection(result):
    spam = next(p for p in result.removed if p.post_id == 5014)
    assert spam.removed_stage == "post_selection"
    assert len(result.feed) == result.top_k - 1  # selected, then removed: the feed ships one short


def test_repeated_author_is_attenuated(result):
    posts = sorted((p for p in result.scored if p.author_handle == "@ml_researcher"), key=lambda p: -p.weighted_score)
    assert [round(p.diversity_multiplier, 3) for p in posts] == [1.0, 0.79, 0.643]


def test_oon_penalty_changes_the_order(result):
    ids = [p.post_id for p in result.feed]
    data_viz = next(p for p in result.scored if p.post_id == 5005)
    tech = next(p for p in result.scored if p.post_id == 5006)
    assert data_viz.weighted_score > tech.weighted_score       # ahead before the adjustment
    assert ids.index(5006) < ids.index(5005)                    # behind after it


def test_rage_bait_sinks_to_the_bottom(result):
    rage = next(p for p in result.scored if p.post_id == 5007)
    assert rage.raw_weighted_sum < 0 and rage.final_score == 0.0


def test_funnel_accounts_for_every_candidate(fixtures, result):
    _, candidates = fixtures
    f = result.funnel
    assert f.iloc[0]["remaining"] == len(candidates)
    assert f.iloc[-1]["remaining"] == len(result.feed)
    assert f["removed"].sum() == len(candidates) - len(result.feed)


def test_doubling_reply_weight_swaps_same_author_posts(fixtures):
    user, candidates = fixtures
    s = sensitivity(candidates, user, factor=2.0)
    reply = s[s.action == "reply"].set_index("post")["rank_change"]
    assert reply["@ml_researcher (5001)"] == -3
    assert reply["@ml_researcher (5002)"] == 3
