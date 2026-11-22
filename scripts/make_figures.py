"""Draw the README charts from the demo pipeline: python scripts/make_figures.py"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src.extract_config import ACTION_WEIGHTS, AUTHOR_DIVERSITY_DECAY, AUTHOR_DIVERSITY_FLOOR  # noqa: E402
from src.score_explainer import contributions_dataframe, load_fixtures, run_feed, sensitivity  # noqa: E402

OUT = ROOT / "docs" / "images"
BLUE, PINK, GREEN, GREY, INK, MUTED = "#1D9BF0", "#F91880", "#00BA7C", "#AAB8C2", "#0F1419", "#536471"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.titleweight": "bold", "axes.titlesize": 13, "axes.titlelocation": "left",
})


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    user, candidates = load_fixtures()
    result = run_feed(candidates, user, top_k=7)

    # 1. One post's score, broken into predictions
    post = result.feed[0]
    df = contributions_dataframe(post)
    df = df[df["contribution"] != 0].sort_values("contribution")
    fig, ax = plt.subplots(figsize=(8, 5.6))
    ax.barh(df["action"], df["contribution"], color=[BLUE if v > 0 else PINK for v in df["contribution"]])
    for y, (v, p, w) in enumerate(zip(df["contribution"], df["probability"], df["weight"])):
        ax.text(v + (0.03 if v > 0 else -0.03), y, f"{p:.2f} × {w:g}", va="center",
                ha="left" if v > 0 else "right", fontsize=8, color=MUTED)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("contribution to the score  (probability × weight)")
    ax.set_title(f"Why {post.author_handle}'s video ranks #1 (weighted score {post.weighted_score:.2f})")
    ax.set_xlim(df["contribution"].min() - 0.5, df["contribution"].max() + 0.6)
    save(fig, "score_breakdown.png")

    # 2. Every feed post: weighted score, after diversity, final
    posts = sorted(result.scored, key=lambda p: -p.final_score)
    labels = [f"{p.author_handle}\n({p.post_id})" for p in posts]
    x = range(len(posts))
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar([i - 0.27 for i in x], [p.weighted_score for p in posts], 0.27, label="Weighted score", color=GREY)
    ax.bar(list(x), [p.score_after_diversity for p in posts], 0.27, label="After author diversity", color=BLUE)
    ax.bar([i + 0.27 for i in x], [p.final_score for p in posts], 0.27, label="After out-of-network (final)", color=GREEN)
    ax.set_xticks(list(x), labels, fontsize=8, rotation=30, ha="right")
    ax.set_ylabel("score")
    ax.legend(frameon=False, loc="upper right")
    ax.set_title("After the weighted sum: repeated authors and discovered posts are scaled down")
    save(fig, "score_adjustments.png")

    # 3. Diversity curve
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    from src.extract_config import diversity_multiplier
    n = list(range(1, 9))
    m = [diversity_multiplier(i - 1) for i in n]
    ax.plot(n, m, marker="o", color=BLUE)
    ax.axhline(AUTHOR_DIVERSITY_FLOOR, color=PINK, ls="--", lw=1)
    ax.text(1, AUTHOR_DIVERSITY_FLOOR - 0.08, f"floor = {AUTHOR_DIVERSITY_FLOOR}", ha="left", color=PINK, fontsize=9)
    for i, v in zip(n[:4], m[:4]):
        ax.text(i + 0.12, v + 0.02, f"{v:.2f}", fontsize=9, color=INK)
    ax.set_ylim(0, 1.1)
    ax.set_xlabel("n-th post by the same author in this feed")
    ax.set_ylabel("score multiplier")
    ax.set_title(f"Author diversity: (1 − {AUTHOR_DIVERSITY_FLOOR}) × {AUTHOR_DIVERSITY_DECAY}ⁿ + {AUTHOR_DIVERSITY_FLOOR}")
    save(fig, "diversity_curve.png")

    # 4. Filter funnel (steps that removed something)
    f = result.funnel
    f = f[(f["removed"] > 0) | (f["stage"] == "sourcing")].reset_index(drop=True)
    colors = {"sourcing": GREY, "pre_scoring": BLUE, "selection": GREEN, "post_selection": PINK}
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    ax.barh(f["step"], f["remaining"], color=[colors[s] for s in f["stage"]])
    for y, (r, rem) in enumerate(zip(f["removed"], f["remaining"])):
        ax.text(rem + 0.2, y, f"{rem} left" + (f"  (−{r})" if r else ""), va="center", fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, f["remaining"].max() + 5)
    ax.set_xlabel("posts remaining")
    ax.set_title("16 candidates in, 6 posts out")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=colors[k], label=l) for k, l in
                       [("pre_scoring", "filter before scoring"), ("selection", "top-K selection"),
                        ("post_selection", "safety filter after selection")]], frameon=False, loc="lower right", fontsize=9)
    save(fig, "filter_funnel.png")

    # 5. Sensitivity heatmap (actions that change anything)
    s = sensitivity(candidates, user, factor=2.0)
    pivot = s.pivot_table(index="action", columns="post", values="rank_change", aggfunc="first")
    pivot = pivot[(pivot != 0).any(axis=1)]
    fig, ax = plt.subplots(figsize=(9, 2.2 + 0.45 * len(pivot)))
    im = ax.imshow(pivot.values, cmap="coolwarm_r", vmin=-3, vmax=3, aspect="auto")
    ax.set_xticks(range(pivot.shape[1]), [c.replace(" (", "\n(") for c in pivot.columns], fontsize=8)
    ax.set_yticks(range(pivot.shape[0]), pivot.index)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v = int(pivot.values[i, j])
            ax.text(j, i, f"{v:+d}" if v else "0", ha="center", va="center", fontsize=10,
                    color="white" if abs(v) >= 2 else INK, fontweight="bold" if v else "normal")
    ax.set_title(f"Double one weight: only {len(pivot)} of {len(ACTION_WEIGHTS)} change the feed order")
    for sp in ax.spines.values():
        sp.set_visible(False)
    save(fig, "sensitivity.png")

    # 6. Sweep the reply weight
    rows: dict[str, list[tuple[float, int]]] = {}
    for k in range(13):
        mult = k / 4
        for p in run_feed(candidates, user, {"reply": ACTION_WEIGHTS["reply"] * mult}).feed:
            rows.setdefault(f"{p.author_handle} ({p.post_id})", []).append((mult, p.rank))
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    palette = [BLUE, GREEN, PINK, "#FFAD1F", "#794BC4", MUTED, "#17BF63"]
    for (name, pts), c in zip(rows.items(), palette):
        ax.plot([a for a, _ in pts], [b for _, b in pts], marker="o", ms=4, label=name, color=c)
    ax.invert_yaxis()
    ax.set_yticks(range(1, 7))
    ax.set_xlabel("reply weight multiplier (1.0 = default)")
    ax.set_ylabel("feed position")
    ax.legend(frameon=False, fontsize=8, bbox_to_anchor=(1.01, 1), loc="upper left")
    ax.set_title("Raise the reply weight and two posts by one author swap")
    save(fig, "reply_sweep.png")
    print("Saved charts to", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
