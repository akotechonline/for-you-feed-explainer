# For You Feed Explainer Lab

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/demo-Streamlit-FF4B4B.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

When X open-sourced the code behind the **For You** feed, most people saw thousands of lines of Rust and Python. I built something simpler: a small app that shows **how a post actually gets its score** — step by step, with fake users and fake posts so nothing touches real data.

This is a **learning and portfolio project**, not an official X product. I'm not affiliated with X or xAI.

**Want the honest take on what's strong, what's weak, and how to talk about it in interviews?** Read [docs/PROJECT_ANALYSIS.md](docs/PROJECT_ANALYSIS.md).

---

## What problem does this solve?

The open-source repo ([xai-org/x-algorithm](https://github.com/xai-org/x-algorithm)) explains *what* runs in production. It's still hard to answer questions like:

- Why would post A rank above post B?
- What happens if you care more about "time spent reading" than "likes"?
- How much work is filtering vs ranking?

This project turns those ideas into buttons and charts you can click through in a browser.

---

## Run it locally (about 5 minutes)

```bash
git clone https://github.com/akotechonline/for-you-feed-explainer.git
cd for-you-feed-explainer

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac / Linux

pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Your browser opens at `http://localhost:8501`.

### Three tabs to try

| Tab | In plain English |
|-----|------------------|
| **Ranked feed** | A mock For You timeline. Green = posts from people you follow. Blue = posts the system found elsewhere. |
| **Why this post?** | A breakdown of the score: likes, reposts, dwell time, block risk, etc. Each one adds or subtracts points. |
| **Filter funnel** | Posts that never make it to ranking — duplicates, stuff you've already seen, spam, your own posts, and more. |

**Sidebar:** drag the sliders (dwell, repost, favorite, video) and watch the order of posts change. That's the same kind of knob product teams tune in the real system.

---

## How the real For You feed works (short version)

Think of it as a factory line:

1. **Gather candidates** — Recent posts from people you follow (**Thunder**) plus posts discovered by search/ML from everywhere else (**Phoenix retrieval**).
2. **Predict engagement** — A transformer model guesses how likely you are to like, reply, repost, dwell, block the author, etc. (**Phoenix ranking**).
3. **Turn predictions into one number** — Multiply each guess by a weight and add them up. Bad outcomes (block, mute, report) count negative. (**Weighted scorer**)
4. **Spread out repeated authors** — If the same person has three posts near the top, the 2nd and 3rd get pushed down a bit. (**Author diversity**)
5. **Filter junk** — Remove duplicates, old posts, things you've seen, blocked accounts, unsafe content, etc.
6. **Show the top K** — That's your feed.

```mermaid
flowchart LR
  subgraph gather [Step1_Gather]
    T[People_you_follow]
    P[Discovered_posts]
  end
  subgraph score [Step2_and_3]
    M[Predict_many_actions]
    W[Combine_into_one_score]
  end
  subgraph polish [Step4_and_5]
    D[Spread_out_same_author]
    F[Filter_bad_posts]
  end
  T --> M
  P --> M
  M --> W --> D --> F --> Feed[Your_feed]
```

**One subtle detail worth knowing:** when the model scores posts, each post is judged on its own against your history — not against the other posts in the batch. That keeps scores stable and easier to cache in production.

---

## What's in this repo vs the official X repo

| What you see here | Where it comes from in [x-algorithm](https://github.com/xai-org/x-algorithm) |
|-------------------|-------------------------------------------------------------------------------|
| Score math in Python | `home-mixer/scorers/weighted_scorer.rs` |
| Same-author penalty | `home-mixer/scorers/author_diversity_scorer.rs` |
| Filter order | `home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs` |
| Fake engagement numbers in JSON | Written by hand for the demo — **not** live model output unless you turn on live mode |
| Optional real model run | `phoenix/run_pipeline.py` |

Clone the official repo separately if you want the full codebase:

```bash
git clone https://github.com/xai-org/x-algorithm.git
```

---

## Want to run X's actual mini model? (optional)

The real weights are large (~3 GB, Git LFS). Follow the steps in [phoenix/README](https://github.com/xai-org/x-algorithm/tree/main/phoenix), then check **Try live Phoenix pipeline** in the app sidebar.

Most people can skip this — the demo mode is enough to understand the *logic*.

---

## Folder layout

```
app/streamlit_app.py     ← the UI
src/                     ← scoring, diversity, config
data/synthetic/          ← fake user + 12 fake posts
tests/                   ← quick sanity checks
docs/                    ← analysis, social thread, GitHub help
```

Run tests:

```bash
python tests/test_score_explainer.py
```

---

## Please read this before you share it online

| Be honest about… | Why |
|------------------|-----|
| Weights in the demo | They're realistic placeholders, not leaked production numbers. |
| The numbers on each post | Hand-picked for storytelling unless you run the real Phoenix model. |
| The filter chart | Only some filters remove posts in the demo; others show zero by design. |
| What this proves | You understand the pipeline and can explain it — not that you rebuilt X at scale. |

More detail: [docs/PROJECT_ANALYSIS.md](docs/PROJECT_ANALYSIS.md)

---

## Sharing on X or LinkedIn

Ready-made thread: [docs/SOCIAL_THREAD.md](docs/SOCIAL_THREAD.md)

---

## Author

**Rasheed Akorede** ([@akotechonline](https://github.com/akotechonline))

- GitHub: [github.com/akotechonline](https://github.com/akotechonline)
- X: [@akotechonline](https://x.com/akotechonline)
- Email: [akotechonline@gmail.com](mailto:akotechonline@gmail.com)

Questions or feedback? Reach out on any of the above — same handle everywhere.

---

## License

This demo is [MIT](LICENSE). The upstream [x-algorithm](https://github.com/xai-org/x-algorithm) project is Apache 2.0.
