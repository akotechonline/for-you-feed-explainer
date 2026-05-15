# Is this project actually good? An honest review

I built this as a weekend portfolio piece on top of [X's open-source For You code](https://github.com/xai-org/x-algorithm). Here's a straight answer on who it's for, what lands well, and what you should not claim.

---

## Bottom line

**It's a strong "explain and show" project.** It works well if you want recruiters or people on social media to *get* how modern feeds are built — without you pretending you have X's private data or exact production settings.

**It's not a deep ML research project.** There's no model training, no A/B test, no "we improved NDCG by 12%." That's fine if you know that's not the goal.

---

## Who will care?

**Hiring managers and data science leads — yes.**  
You read real production code, understood multi-signal ranking (not just "one relevance score"), and shipped something people can click. That's rarer than another Titanic survival notebook.

**Recommendation engineers — mostly yes.**  
The formulas match what's in the open-source Rust. They'll notice the weights are stand-ins, but the *structure* is right.

**ML researchers looking for papers — probably not.**  
No new model, no benchmark, no dataset paper.

**Twitter / LinkedIn — yes, if you're clear.**  
The topic is hot. A 60-second screen recording plus one clear insight ("the feed predicts 15 things, not one score") beats a long README.

---

## What I think works well

**You didn't bite off too much.**  
Rebuilding all of X in a weekend would be nonsense. You took the scoring layer — the part that turns model outputs into an ordered feed — and made it visible. That shows good judgment.

**The sliders matter.**  
When someone moves "dwell weight" up and a video post jumps to #1, they *feel* how product and ML interact. Static plots don't do that.

**You can point to real files.**  
The Python code follows `weighted_scorer.rs` and `author_diversity_scorer.rs`. In an interview you can say: "I traced this line in their repo, then reimplemented it here."

**You used fake data on purpose.**  
Saying "synthetic only" builds trust. The worst portfolio move is implying you ranked real users.

**The fake posts tell a story.**  
Same author three times, one "rage bait" post with high block probability, posts that get filtered for spam or "already seen." The demo teaches something; it's not random decimals.

---

## What to watch out for (the uncomfortable part)

**The weights are not X's real weights.**  
Production uses internal config we don't have. If you post "these are X's exact numbers," you'll get pushback. Say: "same formula, demo weights."

**By default, the model didn't run.**  
Unless you download the ~3 GB Phoenix bundle, the "probabilities" on each post are written in JSON for the story. The app still teaches how scores combine — but say that out loud.

**The filter funnel is only partly simulated.**  
Some filters only drop posts when we tagged them in the fake data. Other rows show "0 removed." That's OK for a teaching demo; it's not OK if you call it a full production replay.

**Don't ship the whole `x-algorithm` repo inside yours.**  
It's huge and it's someone else's project. Link to it instead.

**This alone won't carry a senior ML hire.**  
Pair it with something that has metrics — churn model, search ranking eval, etc.

**Streamlit is for demos.**  
It's perfect here. Just don't call it a "production microservice."

---

## What to say in an interview

**Good:**  
*"I read the open-source Home Mixer scoring code and rebuilt the weighted sum and author-diversity steps in Python on synthetic posts. Then I built a small UI where you can change weights and see the feed reorder — the same tradeoffs product teams care about."*

**Avoid:**  
*"I replicated X's algorithm"* or *"I ranked real users."*

---

## Ideas if you extend it later

- Pipe real output from `run_pipeline.py` into one screen.
- A heatmap: "which weight changes the top 3 most?"
- Host on Streamlit Cloud and put the link in the README.
- A short GIF in the README when the dwell slider moves.

None of that is required for the project to be useful today.

---

**Project by [@akotechonline](https://github.com/akotechonline)** — [akotechonline@gmail.com](mailto:akotechonline@gmail.com)
