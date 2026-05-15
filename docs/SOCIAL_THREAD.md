# Social thread draft (X / LinkedIn)

Copy-paste and attach screenshots from the Streamlit app.

---

**Post 1 — Hook**

X open-sourced the algorithm behind the For You feed.

As a data scientist, I spent a weekend turning the Rust/Python serving code into something you can *see* — not just read.

Here's what I built (synthetic data only) 🧵

GitHub: https://github.com/YOUR_USERNAME/for-you-feed-explainer

---

**Post 2 — Architecture**

The feed isn't one model. It's a pipeline:

• **Thunder** → posts from people you follow (in-network)
• **Phoenix retrieval** → ML discovery from a global corpus (out-of-network)
• **Phoenix ranker** → Grok-based transformer predicts 15+ engagement types
• **Home Mixer** → weights, diversity, filters, top-K

[Screenshot: Ranked feed tab showing Thunder vs Phoenix badges]

---

**Post 3 — Multi-action scoring**

There is no single "relevance" score.

The ranker outputs P(like), P(repost), P(dwell), P(block), P(mute), and more.

Final score = weighted sum of all predictions.

Negative signals actively push content down.

[Screenshot: Why this post? — contribution bar chart]

---

**Post 4 — Counterfactual**

Product teams don't just train models — they tune weights.

I added sliders for dwell / repost / favorite weights.

Move dwell up → video and long-read posts climb.

Same model, different feed.

[Screenshot: sidebar sliders + changed ranking]

---

**Post 5 — Author diversity**

Three posts from the same author won't all stay at the top.

After sorting by score, each repeat author gets a decay multiplier:

`score × ((1 - floor) × decay^position + floor)`

Same formula as `author_diversity_scorer.rs` in the open-source repo.

[Screenshot: author diversity table / chart]

---

**Post 6 — Filter funnel**

Ranking is the visible part. Filters do the silent work:

duplicates, age, seen posts, blocked authors, muted keywords, spam/VF…

In my synthetic demo, 4 posts never make it to scoring.

[Screenshot: Filter funnel tab]

---

**Post 7 — CTA**

Built with:
• xai-org/x-algorithm (Apache 2.0)
• Synthetic users & posts only
• Streamlit explainer + Python reimplementation of weighted scoring

Repo: [your-repo-url]

If you're hiring for recsys / ML: this is how I translate production code into experiments.

DM me or comment "explainer" for the notebook walkthrough.

---

## 60-second demo script (Loom / screen recording)

1. (0:00) Open app → "Ranked feed" tab — point at Thunder vs Phoenix tags
2. (0:15) Click post #1 → switch to "Why this post?" — scroll the contribution chart
3. (0:30) Sidebar: bump **dwell weight multiplier** to 2.0 — show rank change
4. (0:45) "Filter funnel" tab — scroll removed count
5. (0:55) End on GitHub README URL

---

## Screenshot checklist

- [ ] Ranked feed with 7 posts and source badges
- [ ] Why this post? bar chart (pick @sports_pulse or toxic post for contrast)
- [ ] Counterfactual: before/after slider on dwell
- [ ] Filter funnel bar chart
- [ ] Author diversity table for @ml_researcher (3 posts)
