"""Smoke tests for scoring and filters."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.extract_config import diversity_multiplier
from src.score_explainer import load_fixtures, rank_candidates, simulate_filter_funnel


def test_diversity_multiplier_decreases():
    assert diversity_multiplier(0) > diversity_multiplier(1) > diversity_multiplier(2)


def test_filters_remove_expected_posts():
    _, candidates = load_fixtures()
    ranked = rank_candidates(candidates, top_k=20)
    removed_ids = {p.post_id for p in ranked if p.removed_by_filter}
    assert 5010 in removed_ids  # self post
    assert 5008 in removed_ids  # seen
    assert 5011 in removed_ids  # spam/muted


def test_feed_has_seven_eligible():
    _, candidates = load_fixtures()
    ranked = rank_candidates(candidates, top_k=7)
    feed = [p for p in ranked if p.rank > 0]
    assert len(feed) == 7


def test_funnel_shrinks():
    user, candidates = load_fixtures()
    df = simulate_filter_funnel(candidates, user)
    assert df.iloc[0]["remaining"] == len(candidates)
    assert df.iloc[-1]["remaining"] < len(candidates)


if __name__ == "__main__":
    test_diversity_multiplier_decreases()
    test_filters_remove_expected_posts()
    test_feed_has_seven_eligible()
    test_funnel_shrinks()
    print("All tests passed.")
