# Project analysis: effectiveness, strengths, and limitations

## How effective is this as a portfolio piece?

**Verdict: Strong for communication and recsys literacy; moderate for ML depth.**

| Audience | Effectiveness | Why |
|----------|---------------|-----|
| Hiring managers (DS / ML) | **High** | Shows you read production code, understand multi-objective ranking, and can ship a demo—not just a Kaggle notebook. |
| Recsys engineers | **Medium–High** | Formula alignment with open-source Rust is credible; weights are illustrative, not production values. |
| ML researchers | **Low–Medium** | No training, no offline metrics, no A/B story—by design. |
| Social / brand | **High** | Timely topic (X algorithm OSS), clear visuals, honest disclaimers. |

The project is **most effective** when paired with a 60-second screen recording and a thread that explains *one insight* (e.g. “15 actions, not one score”). Recruiters remember the explainer, not the line count.

---

## What works well (the good)

1. **Right scope for a weekend** — You did not pretend to rebuild X. You translated serving logic into something inspectable. That reads as mature judgment.

2. **Counterfactual UI** — Sliders that change rank order demonstrate product thinking. Many portfolios only show static EDA.

3. **Traceability to source** — `extract_config.py` cites `weighted_scorer.rs`, `author_diversity_scorer.rs`, and filter order from `phoenix_candidate_pipeline.rs`. Reviewers can verify you read real code.

4. **Synthetic data ethics** — Clear disclaimers avoid the worst portfolio mistake: implying access to private engagement data.

5. **Stress-test fixtures** — Same-author cluster, negative-signal post, filter removals—the demo tells a story, not random numbers.

6. **Tests** — Small smoke tests signal engineering hygiene without overbuilding.

---

## Weaknesses and risks (the honest part)

1. **Weights are not production values** — The public `x-algorithm` repo references a `params` crate that is not fully open. Demo weights are illustrative. **Do not claim** “these are X’s exact weights” on LinkedIn or in interviews.

2. **No live Phoenix model by default** — Without ~3 GB LFS artifacts, rankings use hand-set `P(action)` in JSON. Skeptics will ask: “Did the model actually run?” Answer honestly: demo mode reimplements the *scoring layer*; optional path runs `run_pipeline.py`.

3. **Filter funnel is partially simulated** — Only filters with flags in synthetic JSON remove posts; other stages show “0 removals.” That is fine if labeled as simulation, misleading if presented as full pipeline replay.

4. **Nested `x-algorithm` clone** — Should not be committed to your repo (size, license clutter, duplicate of upstream). Link to [xai-org/x-algorithm](https://github.com/xai-org/x-algorithm) instead.

5. **Not a substitute for real ML work** — No calibration curves, no replay on logs, no retrieval recall@K. For senior ML roles, pair this with a project that has offline evaluation.

6. **Streamlit ≠ production** — Fine for portfolio; do not oversell as “production-ready service.”

---

## How to talk about it in interviews

**Say:** “I read the open-source Home Mixer scoring path and rebuilt the weighted sum and author-diversity logic in Python with synthetic candidates, then built a counterfactual UI to show how product weights change the feed.”

**Do not say:** “I replicated X’s For You algorithm” or “I ranked real users.”

---

## Suggested improvements (v2, optional)

- Wire one real `run_pipeline.py` output into the UI (even top-10 from sports corpus).
- Sensitivity heatmap: which weight moves top-3 most.
- Streamlit Community Cloud deploy link in README.
- GIF in README (rank change when dwell slider moves).
