"""
For You Feed Explainer Lab — Streamlit demo.

Run from project root:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.express as px
import streamlit as st

from src.diversity_demo import author_diversity_table, diversity_curve
from src.extract_config import ACTION_WEIGHTS, POSITIVE_ACTIONS, NEGATIVE_ACTIONS
from src.pipeline_runner import artifacts_available, run_live_pipeline, status_message
from src.score_explainer import (
    contributions_dataframe,
    load_fixtures,
    rank_candidates,
    simulate_filter_funnel,
)

st.set_page_config(
    page_title="For You Feed Explainer Lab",
    page_icon="📊",
    layout="wide",
)

st.title("For You Feed Explainer Lab")
st.caption(
    "Educational demo based on [xai-org/x-algorithm](https://github.com/xai-org/x-algorithm). "
    "Synthetic users only — not affiliated with X."
)
st.info(status_message())

user, candidates = load_fixtures()

with st.sidebar:
    st.header("Counterfactual weights")
    st.markdown("Adjust how much each action type affects ranking.")
    weight_overrides: dict[str, float] = {}
    for action in ("dwell", "repost", "favorite", "video_view"):
        base = ACTION_WEIGHTS[action]
        mult = st.slider(
            f"{action} weight multiplier",
            min_value=0.0,
            max_value=3.0,
            value=1.0,
            step=0.1,
            key=f"w_{action}",
        )
        weight_overrides[action] = base * mult

    top_k = st.slider("Top K in feed", 3, 10, 7)
    st.divider()
    st.markdown("**Synthetic user**")
    st.write(f"ID `{user['user_id']}` — follows {len(user['following_author_ids'])} accounts")
    if st.checkbox("Try live Phoenix pipeline", value=False):
        if artifacts_available():
            if st.button("Run run_pipeline.py"):
                with st.spinner("Running retrieval → ranking…"):
                    ok, msg = run_live_pipeline(top_k=20)
                if ok:
                    st.code(msg)
                else:
                    st.error(msg)
        else:
            st.warning(
                "Artifacts missing. See README for Git LFS download instructions."
            )

effective_weights = {**ACTION_WEIGHTS}
for action, w in weight_overrides.items():
    effective_weights[action] = w

ranked = rank_candidates(candidates, weight_overrides=effective_weights, top_k=top_k)
feed = [p for p in ranked if p.removed_by_filter is None and p.rank > 0]

tab_feed, tab_why, tab_funnel = st.tabs(["Ranked feed", "Why this post?", "Filter funnel"])

with tab_feed:
    st.subheader("Two sources, one ranker")
    col1, col2, col3 = st.columns(3)
    col1.metric("Thunder (in-network)", sum(1 for p in feed if p.source == "thunder"))
    col2.metric("Phoenix (out-of-network)", sum(1 for p in feed if p.source == "phoenix"))
    col3.metric("Filtered out", sum(1 for p in ranked if p.removed_by_filter))

    for p in feed:
        src_badge = "🟢 Thunder" if p.source == "thunder" else "🔵 Phoenix"
        net = "in-network" if p.in_network else "out-of-network"
        with st.container(border=True):
            st.markdown(
                f"**#{p.rank}** {src_badge} · {net} · {p.author_handle} · "
                f"score `{p.final_score:.3f}`"
            )
            st.write(p.text[:200])
            c1, c2, c3 = st.columns(3)
            c1.metric("Weighted", f"{p.weighted_score:.3f}")
            c2.metric("Diversity ×", f"{p.diversity_multiplier:.3f}")
            c3.metric("Final", f"{p.final_score:.3f}")

    st.subheader("Author diversity impact")
    div_df = author_diversity_table()
    if not div_df.empty:
        st.dataframe(div_df, use_container_width=True, hide_index=True)
        fig = px.bar(
            div_df,
            x="post_id",
            y="score_after_diversity",
            color="author_handle",
            title="Same-author posts are attenuated (2nd and 3rd from @ml_researcher)",
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.caption("No duplicate authors in top results.")

with tab_why:
    st.subheader("It's not one relevance score — 15+ predicted actions")
    if not feed:
        st.warning("No eligible posts in feed.")
    else:
        labels = {p.post_id: f"#{p.rank} {p.author_handle}" for p in feed}
        selected_id = st.selectbox(
            "Select a post",
            options=[p.post_id for p in feed],
            format_func=lambda pid: labels[pid],
        )
        post = next(p for p in feed if p.post_id == selected_id)

        df = contributions_dataframe(post)
        st.metric("Final score (after diversity + OON)", f"{post.final_score:.4f}")

        fig = px.bar(
            df,
            x="contribution",
            y="action",
            orientation="h",
            color="sign",
            color_discrete_map={"positive": "#1DA1F2", "negative": "#E0245E"},
            title="Score = Σ P(action) × weight",
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            df[["action", "probability", "weight", "contribution"]].round(4),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("**Positive vs negative signals**")
        pos_sum = df[df["sign"] == "positive"]["contribution"].sum()
        neg_sum = df[df["sign"] == "negative"]["contribution"].sum()
        c1, c2 = st.columns(2)
        c1.metric("Positive contributions", f"{pos_sum:.3f}")
        c2.metric("Negative contributions", f"{neg_sum:.3f}")

        st.caption(
            "Candidate isolation: each post's predictions are independent of other "
            "candidates in the batch (Phoenix ranking transformer)."
        )

with tab_funnel:
    st.subheader("Half the work is what you don't show")
    funnel_df = simulate_filter_funnel(candidates, user)
    st.dataframe(funnel_df, use_container_width=True, hide_index=True)

    fig = px.bar(
        funnel_df,
        x="filter",
        y="remaining",
        color="stage",
        title="Candidates remaining after each filter stage",
    )
    fig.update_xaxes(tickangle=45)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Diversity multiplier by same-author position**")
    curve = diversity_curve()
    st.plotly_chart(
        px.line(curve, x="same_author_position", y="multiplier", markers=True),
        use_container_width=True,
    )

    removed = [p for p in ranked if p.removed_by_filter]
    if removed:
        st.markdown("**Posts removed in this synthetic session**")
        for p in removed:
            st.write(f"- `{p.post_id}` — {p.removed_by_filter}: {p.text[:80]}…")

st.sidebar.markdown("---")
st.sidebar.caption(
    "Built by [@akotechonline](https://x.com/akotechonline) · "
    "[GitHub](https://github.com/akotechonline) · "
    "[akotechonline@gmail.com](mailto:akotechonline@gmail.com)"
)

with st.expander("Action weights (demo defaults)"):
    st.json({k: ACTION_WEIGHTS[k] for k in sorted(ACTION_WEIGHTS)})
    st.caption(f"Positive: {', '.join(POSITIVE_ACTIONS[:5])}…")
    st.caption(f"Negative: {', '.join(NEGATIVE_ACTIONS)}")
