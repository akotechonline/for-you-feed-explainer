"""
For You Feed Explainer Lab: Streamlit demo.

Run from project root:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.diversity_demo import author_diversity_table, diversity_curve
from src.extract_config import (
    ACTION_WEIGHTS,
    AUTHOR_DIVERSITY_DECAY,
    AUTHOR_DIVERSITY_FLOOR,
    NEGATIVE_ACTIONS,
    OON_WEIGHT_FACTOR,
    POSITIVE_ACTIONS,
)
from src.pipeline_runner import artifacts_available, run_live_pipeline, status_message
from src.score_explainer import (
    contributions_dataframe,
    load_fixtures,
    run_feed,
    score_steps,
    sensitivity,
)

BLUE, PINK, GREEN, GREY = "#1D9BF0", "#F91880", "#00BA7C", "#8899A6"
UPSTREAM = "https://github.com/xai-org/x-algorithm/tree/0bfc279"

st.set_page_config(page_title="For You Feed Explainer Lab", page_icon="📊", layout="wide")

st.title("For You Feed Explainer Lab")
st.caption(
    f"How X's open-source For You ranking turns 15+ predictions into one ordered feed. "
    f"Based on [xai-org/x-algorithm]({UPSTREAM}). Synthetic user and posts only; not affiliated with X."
)

user, candidates = load_fixtures()

# ---------------------------------------------------------------------------
# Sidebar: weights you can change
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Try changing the weights")
    st.markdown(
        "Each predicted action is multiplied by a weight. Move a slider and watch the feed reorder. "
        "1.0 means the demo default."
    )
    multipliers: dict[str, float] = {}
    for action in ("dwell", "repost", "favorite", "video_view", "block_author"):
        multipliers[action] = st.slider(f"{action} × weight", 0.0, 3.0, 1.0, 0.1, key=f"w_{action}")
    with st.expander("More actions"):
        for action in ACTION_WEIGHTS:
            if action not in multipliers:
                multipliers[action] = st.slider(f"{action} ×", 0.0, 3.0, 1.0, 0.1, key=f"w_{action}")
    top_k = st.slider("Feed size (top K)", 3, 10, 7)

    st.divider()
    st.markdown(f"**Synthetic user:** {user['display_name']}")
    st.caption(
        f"Follows {len(user['following_author_ids'])} accounts · muted: “{', '.join(user['muted_keywords'])}” · "
        f"blocked {len(user['blocked_author_ids'])} account"
    )
    st.caption(status_message())
    if st.checkbox("Try the live Phoenix model", value=False):
        if artifacts_available():
            if st.button("Run run_pipeline.py"):
                with st.spinner("Running retrieval → ranking…"):
                    ok, msg = run_live_pipeline(top_k=20)
                (st.code if ok else st.error)(msg)
        else:
            st.warning("Model files not installed. See the README section on the live model.")
    st.divider()
    st.caption(
        "Built by [Rasheed Adigun](https://rasheedadigun.com/) · "
        "[X @rasheedadigun_](https://x.com/rasheedadigun_) · "
        "[LinkedIn](https://www.linkedin.com/in/rasheedadigun) · "
        "[GitHub](https://github.com/akotechonline/for-you-feed-explainer)"
    )

overrides = {a: ACTION_WEIGHTS[a] * m for a, m in multipliers.items() if m != 1.0}
result = run_feed(candidates, user, weight_overrides=overrides, top_k=top_k)
default_ranks = {p.post_id: p.rank for p in run_feed(candidates, user, top_k=top_k).feed}

tab_how, tab_feed, tab_why, tab_whatif, tab_funnel = st.tabs(
    ["How it works", "Ranked feed", "Why this post?", "What if?", "Filter funnel"]
)

# ---------------------------------------------------------------------------
# How it works
# ---------------------------------------------------------------------------
with tab_how:
    st.subheader("From thousands of posts to one feed")
    st.graphviz_chart(
        """
        digraph {
          rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#F5F8FA", fontname="Helvetica"];
          T [label="Thunder\\nposts from people\\nyou follow", fillcolor="#E8F5FD"];
          R [label="Phoenix retrieval\\nposts found across X\\n(two-tower model)", fillcolor="#E8F5FD"];
          F [label="Pre-scoring filters\\nseen, muted, blocked,\\nold, duplicates"];
          P [label="Phoenix ranker\\npredicts 19 actions\\nper post"];
          W [label="Weighted score\\nΣ P(action) × weight"];
          D [label="Author diversity\\n+ out-of-network\\nadjustments"];
          K [label="Top K\\nselection"];
          V [label="Safety check\\n(visibility filter)"];
          Y [label="Your feed", fillcolor="#E6F8F1"];
          T -> F; R -> F; F -> P -> W -> D -> K -> V -> Y;
        }
        """
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Candidates", len(candidates))
    c2.metric("Removed before scoring", sum(1 for p in result.removed if p.removed_stage == "pre_scoring"))
    c3.metric("Scored", len(result.scored))
    c4.metric("Shown", len(result.feed), help="Can be fewer than K: the safety check runs after selection.")
    st.markdown(
        """
**The key idea:** the model doesn't produce one "relevance" number. It predicts how likely *you* are to
like, reply, repost, watch, dwell, follow, and also to block, mute or report. Product teams then decide how
much each of those is worth. That weighting is what you can change in the sidebar.

**Candidate isolation:** the ranker scores each post against your history only, never against the other
posts in the batch. So a post's score doesn't depend on what it happened to be ranked next to, and scores
can be cached.
        """
    )

# ---------------------------------------------------------------------------
# Ranked feed
# ---------------------------------------------------------------------------
with tab_feed:
    st.subheader("Your ranked feed")
    c1, c2, c3 = st.columns(3)
    c1.metric("From people you follow", sum(1 for p in result.feed if p.in_network))
    c2.metric("Discovered elsewhere", sum(1 for p in result.feed if not p.in_network))
    c3.metric("Filtered out", len(result.removed))

    for p in result.feed:
        moved = default_ranks.get(p.post_id)
        delta = "new in feed" if moved is None else (f"↑{moved - p.rank}" if moved > p.rank else (f"↓{p.rank - moved}" if moved < p.rank else ""))
        badge = "🟢 following" if p.in_network else "🔵 discovered"
        with st.container(border=True):
            st.markdown(f"**#{p.rank}** {badge} · {p.author_handle} · final score `{p.final_score:.2f}` {delta}")
            st.write(p.text)
            st.caption(
                f"weighted {p.weighted_score:.2f} × diversity {p.diversity_multiplier:.2f} "
                f"× out-of-network {p.oon_multiplier:.2f} = **{p.final_score:.2f}**"
            )

    st.subheader("Why @ml_researcher doesn't take three spots")
    div_df = author_diversity_table(result)
    if not div_df.empty:
        fig = go.Figure()
        fig.add_bar(x=div_df["post_id"].astype(str), y=div_df["weighted_score"], name="Before diversity", marker_color=GREY)
        fig.add_bar(x=div_df["post_id"].astype(str), y=div_df["score_after_diversity"], name="After diversity", marker_color=BLUE)
        fig.update_layout(barmode="group", xaxis_title="Post", yaxis_title="Score", height=360)
        st.plotly_chart(fig, width="stretch")
        st.dataframe(div_df, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# Why this post?
# ---------------------------------------------------------------------------
with tab_why:
    st.subheader("One score, built from many predictions")
    if not result.feed:
        st.warning("No posts in the feed.")
    else:
        labels = {p.post_id: f"#{p.rank} {p.author_handle}: {p.text[:50]}…" for p in result.feed}
        selected_id = st.selectbox("Pick a post", [p.post_id for p in result.feed], format_func=labels.get)
        post = next(p for p in result.feed if p.post_id == selected_id)

        steps = score_steps(post)
        wf = go.Figure(go.Waterfall(
            x=steps["step"], y=steps["value"].round(3), measure=steps["measure"],
            increasing={"marker": {"color": BLUE}}, decreasing={"marker": {"color": PINK}},
            totals={"marker": {"color": GREEN}}, connector={"line": {"color": "#CCD6DD"}},
            text=steps["value"].round(2), textposition="outside",
        ))
        wf.update_layout(title="The score's journey, step by step", height=420, showlegend=False)
        st.plotly_chart(wf, width="stretch")

        df = contributions_dataframe(post)
        df = df[df["contribution"] != 0]
        fig = px.bar(
            df, x="contribution", y="action", orientation="h", color="sign",
            color_discrete_map={"positive": BLUE, "negative": PINK},
            title="Which predictions pushed it up (blue) or down (pink)",
            hover_data={"probability": ":.3f", "weight": ":.2f"},
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=520)
        st.plotly_chart(fig, width="stretch")
        st.dataframe(df[["action", "probability", "weight", "contribution"]].round(4), width="stretch", hide_index=True)
        st.caption(
            "contribution = probability × weight. A 28% chance of being blocked with a weight of −10 costs 2.8 points, "
            "which is why the rage-bait post sinks."
        )

# ---------------------------------------------------------------------------
# What if?
# ---------------------------------------------------------------------------
with tab_whatif:
    st.subheader("Which weights actually move the feed?")
    factor = st.select_slider("Multiply one weight by", [0.0, 0.5, 2.0, 3.0], value=2.0)
    sens = sensitivity(candidates, user, factor=factor, top_k=top_k)
    pivot = sens.pivot_table(index="action", columns="post", values="rank_change", aggfunc="first")
    order = sens.groupby("action")["rank_change"].apply(lambda s: s.abs().sum()).sort_values(ascending=False)
    pivot = pivot.loc[order.index]
    heat = px.imshow(
        pivot, color_continuous_scale=[[0, PINK], [0.5, "#FFFFFF"], [1, BLUE]], color_continuous_midpoint=0,
        aspect="auto", text_auto=True,
        title=f"Rank change when one weight is ×{factor} (positive = moves up)",
    )
    heat.update_layout(height=620)
    st.plotly_chart(heat, width="stretch")
    st.caption("Rows are sorted by how much they reshuffle the feed. Most weights barely matter here; a few do all the work.")

    st.subheader("Sweep one weight from 0× to 3×")
    action = st.selectbox("Weight to sweep", list(ACTION_WEIGHTS), index=list(ACTION_WEIGHTS).index("dwell"))
    rows = []
    for m in [x / 4 for x in range(13)]:
        for p in run_feed(candidates, user, {action: ACTION_WEIGHTS[action] * m}, top_k=top_k).feed:
            rows.append({"multiplier": m, "post": p.author_handle + f" ({p.post_id})", "rank": p.rank})
    bump = px.line(pd.DataFrame(rows), x="multiplier", y="rank", color="post", markers=True,
                   title=f"Feed position as the {action} weight changes")
    bump.update_yaxes(autorange="reversed", dtick=1)
    st.plotly_chart(bump, width="stretch")

# ---------------------------------------------------------------------------
# Filter funnel
# ---------------------------------------------------------------------------
with tab_funnel:
    st.subheader("A lot of the work is deciding what not to show")
    f = result.funnel
    active = f[(f["removed"] > 0) | (f["stage"] == "sourcing")]
    fig = go.Figure(go.Funnel(y=active["step"], x=active["remaining"], textinfo="value"))
    fig.update_layout(height=480, title="Posts remaining after each step that removed something")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(f, width="stretch", hide_index=True)

    st.markdown("**What was removed, and why**")
    for p in result.removed:
        when = "before scoring" if p.removed_stage == "pre_scoring" else "after selection"
        st.write(f"- `{p.post_id}` {p.author_handle}: **{p.removed_by_filter}** ({when}). {p.text[:80]}")

    st.markdown("**The author-diversity curve**")
    curve = diversity_curve()
    st.plotly_chart(
        px.line(curve, x="nth_post_by_author", y="multiplier", markers=True,
                title=f"multiplier = (1 − {AUTHOR_DIVERSITY_FLOOR}) × {AUTHOR_DIVERSITY_DECAY}^n + {AUTHOR_DIVERSITY_FLOOR}"),
        width="stretch",
    )

with st.expander("All weights and constants used (demo values)"):
    st.json({k: ACTION_WEIGHTS[k] for k in ACTION_WEIGHTS})
    st.caption(f"Positive: {', '.join(POSITIVE_ACTIONS)}")
    st.caption(f"Negative: {', '.join(NEGATIVE_ACTIONS)}")
    st.caption(f"Out-of-network factor {OON_WEIGHT_FACTOR} · diversity decay {AUTHOR_DIVERSITY_DECAY}, floor {AUTHOR_DIVERSITY_FLOOR}")
