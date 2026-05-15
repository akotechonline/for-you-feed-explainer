# For You Feed Explainer Lab

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/demo-Streamlit-FF4B4B.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Interactive portfolio demo** of how [X's open-source For You pipeline](https://github.com/xai-org/x-algorithm) turns predicted engagements into a ranked feed — using **synthetic data only**.

> Not affiliated with X or xAI. Production ranking weights are loaded from internal feature switches; this repo uses **illustrative weights** with the **same formulas** as the open-source Rust scorers.

---

## Why this exists

X open-sourced the *serving* architecture for the For You feed (Thunder, Phoenix, Home Mixer). As a data scientist, the credible move is not to claim you rebuilt their stack — it is to show you **understand** retrieval → multi-action prediction → weighted scoring → diversity → filters, and can **explain** it to non-engineers.

This project does that in a weekend-sized scope: a Streamlit app + Python reimplementation of the scoring path traced from `home-mixer/`.

**Deep dive (strengths, limitations, interview talking points):** [docs/PROJECT_ANALYSIS.md](docs/PROJECT_ANALYSIS.md)

---

## Demo

```bash
git clone https://github.com/YOUR_USERNAME/for-you-feed-explainer.git
cd for-you-feed-explainer
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

| Tab | What you see |
|-----|----------------|
| **Ranked feed** | Top-K posts · Thunder (in-network) vs Phoenix (out-of-network) · diversity-adjusted scores |
| **Why this post?** | Bar chart: contribution = P(action) × weight for 15+ signals |
| **Filter funnel** | How many synthetic candidates each filter stage would drop |

**Sidebar:** counterfactual sliders (dwell, repost, favorite, video) — change product weights and watch ranks move.

---

## Architecture (simplified)

```mermaid
flowchart LR
  subgraph sources [CandidateSources]
    T[Thunder_in_network]
    P[Phoenix_retrieval_OON]
  end
  subgraph rank [PhoenixRanker]
    M[Multi_action_predictions]
  end
  subgraph mixer [HomeMixer]
    W[WeightedScorer]
    D[AuthorDiversity]
    F[Filters]
  end
  T --> M
  P --> M
  M --> W --> D --> F --> Feed[RankedFeed]
```

**Key idea (candidate isolation):** during transformer ranking, candidates cannot attend to each other — only to user context. Scores stay stable regardless of batch composition.

---

## What maps to the open-source repo

| This repo | Upstream (`xai-org/x-algorithm`) |
|-----------|----------------------------------|
| `src/extract_config.py` | `home-mixer/scorers/weighted_scorer.rs`, `author_diversity_scorer.rs` |
| `src/score_explainer.py` | Weighted sum + diversity + OON factor |
| `data/synthetic/` | Hand-authored P(actions) — **not** model output unless you enable live mode |
| `src/pipeline_runner.py` | Optional wrapper for `phoenix/run_pipeline.py` |

Clone upstream separately:

```bash
git clone https://github.com/xai-org/x-algorithm.git
```

---

## Optional: run the real Phoenix mini model

~3 GB artifacts via Git LFS — see [phoenix/README](https://github.com/xai-org/x-algorithm/tree/main/phoenix). Enable **Try live Phoenix pipeline** in the Streamlit sidebar when artifacts are installed.

---

## Project structure

```
├── app/streamlit_app.py
├── src/
│   ├── extract_config.py
│   ├── score_explainer.py
│   ├── diversity_demo.py
│   └── pipeline_runner.py
├── data/synthetic/
├── tests/
├── docs/
│   ├── PROJECT_ANALYSIS.md
│   └── SOCIAL_THREAD.md
└── requirements.txt
```

---

## Tests

```bash
python tests/test_score_explainer.py
```

---

## Honest limitations (read before you post)

| Limitation | Impact |
|------------|--------|
| Illustrative weights | Rank order is directionally right, not production-identical |
| Synthetic P(actions) by default | Shows scoring *logic*, not live model inference |
| Partial filter simulation | Only flagged filters remove posts in the funnel view |
| No offline metrics | Portfolio storytelling, not a research benchmark |

Full critique: [docs/PROJECT_ANALYSIS.md](docs/PROJECT_ANALYSIS.md)

---

## Social sharing

Thread template: [docs/SOCIAL_THREAD.md](docs/SOCIAL_THREAD.md)

---

## License

MIT — see [LICENSE](LICENSE). Upstream [x-algorithm](https://github.com/xai-org/x-algorithm) is Apache 2.0.
