"""Author diversity attenuation demo."""

from __future__ import annotations

import pandas as pd

from src.extract_config import AUTHOR_DIVERSITY_DECAY, AUTHOR_DIVERSITY_FLOOR, diversity_multiplier
from src.score_explainer import ScoredPost, load_fixtures, rank_candidates


def diversity_curve(max_posts: int = 6) -> pd.DataFrame:
    rows = []
    for pos in range(max_posts):
        rows.append(
            {
                "same_author_position": pos,
                "multiplier": diversity_multiplier(pos),
                "decay": AUTHOR_DIVERSITY_DECAY,
                "floor": AUTHOR_DIVERSITY_FLOOR,
            }
        )
    return pd.DataFrame(rows)


def author_diversity_table() -> pd.DataFrame:
    _, candidates = load_fixtures()
    ranked = rank_candidates(candidates, top_k=20)
    eligible = [p for p in ranked if p.removed_by_filter is None]

    by_author: dict[int, list[ScoredPost]] = {}
    for p in eligible:
        by_author.setdefault(p.author_id, []).append(p)

    rows = []
    for author_id, posts in by_author.items():
        if len(posts) < 2:
            continue
        posts_sorted = sorted(posts, key=lambda x: x.weighted_score, reverse=True)
        for i, p in enumerate(posts_sorted):
            rows.append(
                {
                    "author_handle": p.author_handle,
                    "post_id": p.post_id,
                    "weighted_score": round(p.weighted_score, 4),
                    "author_occurrence": i,
                    "diversity_multiplier": round(p.diversity_multiplier, 4),
                    "score_after_diversity": round(p.score_after_diversity, 4),
                    "score_drop_pct": round(
                        (1 - p.diversity_multiplier) * 100, 1
                    ),
                }
            )
    return pd.DataFrame(rows)
