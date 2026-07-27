# 🎬 Hybrid Recommendation System

A production-style movie recommender built on the **two-stage industrial pattern**
(the same shape used by YouTube / Netflix):

> **Retrieval → Learning-to-Rank → Business Rules → Explainability**

It combines **Collaborative Filtering** (SVD + Neural CF) with **Content-Based**
semantic similarity (Sentence Transformers + FAISS), then ranks candidates with a
**LightGBM Learning-to-Rank** model — not a naive weighted average — and explains
every recommendation with real signal contributions.

<!-- TODO(Phase 14): embed reports/figures/architecture.png -->

---

## 🧭 Architecture

```
User
 ↓
Retrieval Layer            (Content/FAISS  +  NCF)  →  Candidate Set (~50)
 ↓
Learning-to-Rank           (LightGBM Ranker)
   features: collaborative, semantic, popularity, freshness,
             movie_age, user_activity, genre_match
 ↓
Business Rules             (diversity re-ranking, popularity penalty, freshness)
 ↓
Explainability             (contribution %: Collaborative 63% / Semantic 27% / Popularity 10%)
 ↓
Top-10 Movies
```

## ✨ Highlights

- **Two-stage retrieval + ranking** — clean separation of candidate generation and ranking.
- **Learning-to-Rank** with `LGBMRanker` (`lambdarank`, optimized for NDCG).
- **Hybrid signals** — SVD, Neural CF, TF-IDF, and semantic embeddings (FAISS ANN).
- **Explainable** — per-recommendation contribution breakdown + human-readable reasons.
- **Cold-start handling** — separate user and movie cold-start paths.
- **MLOps** — MLflow tracking + Model Registry, config-driven (YAML), central logging.
- **Serving** — FastAPI (Swagger) + Streamlit dashboard with a live monitoring panel.
- **Ops** — Dockerized, GitHub Actions CI (ruff + pytest), deployable to Hugging Face Spaces.

## 📊 Evaluation (offline + online)

| Model            | Precision@10 | Recall@10 | NDCG@10 | MAP | Coverage |
|------------------|:------------:|:---------:|:-------:|:---:|:--------:|
| Content-Based    |      —       |     —     |    —    |  —  |    —     |
| SVD              |      —       |     —     |    —    |  —  |    —     |
| Neural CF        |      —       |     —     |    —    |  —  |    —     |
| **Hybrid + LTR** |      —       |     —     |    —    |  —  |    —     |

<!-- Filled in after Phase 10. Also reports Latency / Avg Response Time / Diversity + an A/B simulation (SVD-Hybrid vs NCF-Hybrid CTR). -->

## 🗂️ Project Structure

```
hybrid-recommender/
├── configs/        model.yaml · train.yaml · api.yaml   (no hardcoded params)
├── data/           raw/ · processed/                    (gitignored)
├── notebooks/      01_EDA · 02_ContentBased · 03_Collaborative · 04_Hybrid
├── src/            preprocessing · features · content_based · collaborative
│                   retrieval · ranking · hybrid · evaluation · explainability
│                   config · logger
├── api/            FastAPI service
├── dashboard/      Streamlit app + monitoring
├── models/         embeddings · FAISS index · ncf.pt · ranker.txt  (gitignored)
├── tests/          unit + API integration
└── reports/figures/
```

## 🚀 Quickstart

```bash
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -r requirements.txt

# 1) data + preprocessing + features
python -m src.preprocessing

# 2) train models (content, collaborative, ranker)
python -m src.collaborative
python -m src.ranking

# 3) evaluate
python -m src.evaluation

# 4) serve
uvicorn api.app:app --reload            # http://localhost:8000/docs
streamlit run dashboard/streamlit_app.py
```

## 🔗 Live Demo

<!-- TODO(Phase 14): Hugging Face Spaces link -->

## 📄 License

[MIT](LICENSE) © Taha Jafarnejad
