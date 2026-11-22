# For You Feed Explainer Lab

**How does X decide what goes in your For You feed?** This project takes the ranking code X open-sourced and turns it into something you can click through: a small app and a set of worked examples that show, step by step, how a post earns its place, with synthetic users and posts so no real data is involved.

[![tests](https://github.com/akotechonline/for-you-feed-explainer/actions/workflows/tests.yml/badge.svg)](https://github.com/akotechonline/for-you-feed-explainer/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/demo-Streamlit-FF4B4B.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> An independent learning project. Not affiliated with X or xAI.

![The app's overview tab](docs/images/app_overview.jpg)

---

## The short version

1. The feed doesn't rank posts by one "relevance" score. A model predicts **19 separate things** for every post: how likely you are to like it, reply, repost, watch, keep reading, follow the author… and also to **block, mute or report** it.
2. Each prediction is multiplied by a **weight** and the results are added up. Good outcomes have positive weights; bad outcomes have large negative ones.
3. Two adjustments follow: a **repeated author** is scaled down so one account can't fill your feed, and posts from **outside your network** are scaled down slightly.
4. Filters run **before** scoring (already seen, muted, blocked, too old, duplicates) and a safety filter runs **after** the top posts are chosen.

The weights are the product decision. They say how much a reply is worth compared with a like, or how much a likely block should cost. You can change them in the app and watch the feed reorder.

---

## How the For You algorithm works

This follows the open-source release at [commit `0bfc279`](https://github.com/xai-org/x-algorithm/tree/0bfc279) (15 May 2026), which is the version this project traces. X has published newer versions since, with a restructured ranking layer, so file links below point to that commit.

```mermaid
flowchart LR
    U[Your engagement history<br/>and follow graph] --> S
    subgraph S[1 · Find candidates]
        T[Thunder<br/>recent posts from<br/>accounts you follow]
        R[Phoenix retrieval<br/>two-tower model finds<br/>posts across X]
    end
    S --> F1[2 · Pre-scoring filters<br/>duplicates, too old, your own,<br/>seen, served, muted, blocked]
    F1 --> P[3 · Phoenix ranker<br/>predicts 19 actions<br/>per post]
    P --> W[4 · Weighted score<br/>Σ P × weight]
    W --> D[5 · Author diversity<br/>+ out-of-network factor]
    D --> K[6 · Top K]
    K --> V[7 · Safety filter<br/>spam, violence, deleted]
    V --> Feed[Your feed]
```

### 1. Finding candidates: two sources

- **Thunder (in-network).** An in-memory store of recent posts from accounts you follow, so lookups take well under a millisecond without hitting a database.
- **Phoenix retrieval (out-of-network).** A **two-tower model**. One tower turns *you* (your history and features) into a vector; the other turns *every post* into a vector. Posts whose vectors have the highest dot product with yours are pulled in. Post vectors can be computed ahead of time, which is what makes searching a huge corpus fast.

### 2. Filters before scoring

Cheap checks run first so the expensive model only sees eligible posts. In order: drop duplicates, drop posts whose data failed to load, drop posts that are **too old**, your **own** posts, reposts of the same thing, paywalled posts you can't open, posts you've **already seen** or were **already served** this session, posts with your **muted keywords**, and posts from accounts you've **blocked or muted**.

### 3. The ranker predicts many actions, not one score

**Phoenix** is a transformer adapted from Grok-1. It reads your engagement history plus a batch of candidate posts and outputs a probability for each action. One detail matters a lot: **candidate isolation**. The attention mask stops candidates from looking at each other, so each post is judged only against *your* history. A post's score is the same whatever it happens to be batched with, which keeps scores consistent and lets them be cached.

### 4. The weighted score

```
weighted score = Σ  P(action) × weight(action)
```

Here is the #1 post in the demo, a 45-second sports highlight (`@sports_pulse`):

![Score breakdown for the top post](docs/images/score_breakdown.png)

| | Calculation | Points |
|---|---|---:|
| Repost | 0.45 × 3 | +1.35 |
| Video view | 0.76 × 1.5 | +1.14 |
| Dwell (stays on it) | 0.70 × 1.2 | +0.84 |
| Like | 0.81 × 1 | +0.81 |
| Follow the author | 0.18 × 4 | +0.72 |
| … 9 more positive actions | | +1.68 |
| Not interested | 0.05 × −5 | −0.25 |
| Block, mute, report | | −0.08 |
| **Weighted score** | | **6.20** |

Some details:
- **Video views only count for videos longer than a minimum length.** A 2-second clip gets no video credit.
- **Negative totals are floored.** If the bad outcomes outweigh the good ones, the score is pulled up to a fixed offset instead of going negative. With the demo's offset of 0, those posts all land at 0.
- **Small probabilities with big weights matter.** The rage-bait post has a 28% chance of being blocked: 0.28 × −10 = **−2.8 points**. Together with "not interested", mute and report, its total is −7.77, so it sinks to 0 and last place.

### 5. Two adjustments: repeated authors and discovered posts

**Author diversity.** Posts are walked in score order. The *n*-th post by the same author is multiplied by

```
multiplier(n) = (1 − floor) × decayⁿ + floor        (n = 0 for the author's first post)
```

![Author diversity curve](docs/images/diversity_curve.png)

In the demo, `@ml_researcher` has three good posts. Their scores go from 4.10, 3.97 and 2.88 to **4.10, 3.14 and 1.85**: the second is cut 21% and the third 36%. Without this step one prolific account could fill the top of the feed.

**Out-of-network factor.** Posts from accounts you don't follow are multiplied by a factor below 1 (0.85 in the demo). `@data_viz_daily` (discovered) scored 4.06 and `@tech_builder` (followed) scored 4.04, but after the factor the discovered post drops to 3.45 and the followed post moves ahead.

![Score adjustments for every post](docs/images/score_adjustments.png)

### 6–7. Top K, then a final safety check

Posts are sorted by final score and the top K are kept. Only then does the **visibility filter** run, removing spam, violence, deleted posts and similar. Because it runs *after* selection, a feed can ship with fewer than K posts. In the demo, a giveaway-spam post scores well enough to be selected, then gets removed, so a 7-post feed ships with 6.

![Filter funnel](docs/images/filter_funnel.png)

---

## What changing the weights shows

**Most weights barely matter; a few do all the work.** Doubling each of the 19 weights one at a time, only **3** change the order of this feed:

![Sensitivity of the feed to each weight](docs/images/sensitivity.png)

**Changes aren't always smooth.** Raise the reply weight and nothing happens until about 2×. Then `@ml_researcher`'s two posts swap places: post 5002 jumps from 6th to 3rd, and 5001 falls from 3rd to 6th.

![Sweeping the reply weight](docs/images/reply_sweep.png)

The reason is the diversity step. 5002 gets more replies than 5001, so a higher reply weight lifts it above 5001 *within the same author*. The author's "first post" slot, which keeps its full score, then moves from 5001 to 5002, and the 21% cut moves the other way. One weight change flips two positions by three places each. That kind of interaction is why ranking teams test weight changes carefully instead of reasoning about them one at a time.

---

## The app

![Why this post? tab](docs/images/app_why_this_post.jpg)

| Tab | What it shows |
|---|---|
| **How it works** | The pipeline as a diagram and how many posts survive each stage |
| **Ranked feed** | The feed, each post's score written out (weighted × diversity × out-of-network), and how far it moved after your slider changes |
| **Why this post?** | A waterfall of one post's score from signals to final, and which predictions pushed it up or down |
| **What if?** | Which weights reshuffle the feed (heatmap), and a sweep of any weight from 0× to 3× |
| **Filter funnel** | Every filter, what it removed and why, and the author-diversity curve |

The sidebar has a slider for every weight and for the feed size.

## Run it

```bash
git clone https://github.com/akotechonline/for-you-feed-explainer.git
cd for-you-feed-explainer
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

The app opens at `http://localhost:8501`.

```bash
python -m pytest -q                # tests: formulas, filters, the app itself
python scripts/make_figures.py     # redraw the charts in docs/images
```

---

## Where each piece comes from

| This project | X's code at `0bfc279` |
|---|---|
| Weighted sum, video-length rule, negative floor | [`home-mixer/scorers/weighted_scorer.rs`](https://github.com/xai-org/x-algorithm/blob/0bfc279/home-mixer/scorers/weighted_scorer.rs) (lines 44–90) |
| Author diversity multiplier | [`home-mixer/scorers/author_diversity_scorer.rs`](https://github.com/xai-org/x-algorithm/blob/0bfc279/home-mixer/scorers/author_diversity_scorer.rs) (lines 29–65) |
| Out-of-network factor | [`home-mixer/scorers/oon_scorer.rs`](https://github.com/xai-org/x-algorithm/blob/0bfc279/home-mixer/scorers/oon_scorer.rs) |
| Filter order, before and after selection | [`home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs`](https://github.com/xai-org/x-algorithm/blob/0bfc279/home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs) (lines 274–321) |
| Two-tower retrieval, candidate isolation | [`README.md`](https://github.com/xai-org/x-algorithm/blob/0bfc279/README.md) and [`phoenix/`](https://github.com/xai-org/x-algorithm/tree/0bfc279/phoenix) |
| Optional live model run | [`phoenix/run_pipeline.py`](https://github.com/xai-org/x-algorithm/blob/0bfc279/phoenix/run_pipeline.py) |

## What's real and what's a stand-in

| Part | In this project |
|---|---|
| **Formulas and order of steps** | Follow X's code |
| **Weights, diversity decay and floor, out-of-network factor, age limit** | **Demo values.** Production loads them from internal config that isn't public |
| **Predictions on each post** | **Hand-written** to tell a story (for example the rage-bait post's high block probability), unless you run the live model |
| **Score normalisation** | X applies a `normalize_score` step after the weighted sum; its code isn't in the release, so it's left out here |
| **Filters** | The seven that apply to this data run from the user's profile (seen, served, muted, blocked, own posts, age, duplicates). The visibility filter reads a label on the post, standing in for X's safety service. The other filters are listed but have nothing to remove |
| **Retrieval and ranking models** | Explained, not run, unless you install the live model (below) |

The point is to understand the logic and the trade-offs, not to claim X's exact production behaviour.

### Optional: run X's actual mini model

X published a small pre-trained Phoenix model (~3 GB, Git LFS). Clone [x-algorithm](https://github.com/xai-org/x-algorithm) into this folder as `x-algorithm/`, follow the steps in its [phoenix README](https://github.com/xai-org/x-algorithm/tree/main/phoenix) to unpack the files, then tick **Try the live Phoenix model** in the sidebar. Most people can skip this; the demo shows the logic.

---

## Project structure

```
app/streamlit_app.py      the app (5 tabs)
src/extract_config.py     weights, constants, filter order, the two formulas
src/score_explainer.py    the pipeline: filters → score → diversity → out-of-network → top K → safety filter
src/diversity_demo.py     author-diversity tables and curve
src/pipeline_runner.py    optional live Phoenix model run
data/synthetic/           1 synthetic user and 16 candidate posts
scripts/make_figures.py   draws the charts in this README
tests/                    formula, filter and app tests
```

## Author

**Rasheed Akorede Adigun**

- Website: [rasheedadigun.com](https://rasheedadigun.com/)
- X: [@rasheedadigun_](https://x.com/rasheedadigun_)
- LinkedIn: [rasheedadigun](https://www.linkedin.com/in/rasheedadigun)
- GitHub: [@akotechonline](https://github.com/akotechonline)

## License

This project is [MIT](LICENSE). X's [x-algorithm](https://github.com/xai-org/x-algorithm) is Apache 2.0.
