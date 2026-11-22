"""Author diversity attenuation demo."""

from __future__ import annotations

import pandas as pd

from src.extract_config import AUTHOR_DIVERSITY_DECAY, AUTHOR_DIVERSITY_FLOOR, diversity_multiplier
from src.score_explainer import FeedResult, ScoredPost


def diversity_curve(max_posts: int = 6) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "same_author_position": pos,
            "nth_post_by_author": pos + 1,
            "multiplier": diversity_multiplier(pos),
            "decay": AUTHOR_DIVERSITY_DECAY,
            "floor": AUTHOR_DIVERSITY_FLOOR,
        }
        for pos in range(max_posts)
    )


def author_diversity_table(result: FeedResult) -> pd.DataFrame:
    """Every author with more than one scored post, and how much each later post was cut."""
    by_author: dict[int, list[ScoredPost]] = {}
    for p in result.scored:
        by_author.setdefault(p.author_id, []).append(p)

    rows = []
    for posts in by_author.values():
        if len(posts) < 2:
            continue
        for i, p in enumerate(sorted(posts, key=lambda x: x.weighted_score, reverse=True)):
            rows.append(
                {
                    "author_handle": p.author_handle,
                    "post_id": p.post_id,
                    "nth_post_by_author": i + 1,
                    "weighted_score": round(p.weighted_score, 3),
                    "diversity_multiplier": round(p.diversity_multiplier, 3),
                    "score_after_diversity": round(p.score_after_diversity, 3),
                    "score_cut_pct": round((1 - p.diversity_multiplier) * 100, 1),
                }
            )
    return pd.DataFrame(rows)
