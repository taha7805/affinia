<div align="center">

# ✦ Affinia

### A multi-domain, explainable recommendation platform

Pick a domain, answer a few questions, and get a curated shortlist — across
**movies, books, games, board games, anime, music and fashion** — where every
pick is explained by the exact signals behind it.

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.138-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-14-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![Tests](https://img.shields.io/badge/tests-48%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)

</div>

> **Live demo:** _add your Hugging Face Spaces / deployment link here_

![Affinia — explained recommendations with real covers](reports/figures/results_books.png)

---

## ✨ Highlights

- **7 domains, one engine.** A user answering onboarding questions is a brand-new
  user (cold-start), so recommendation is content/preference based — and the same
  engine powers every domain.
- **Genuinely useful, domain-tailored questions.** Board Games asks *player count*
  and *play time*; Anime asks *format*; Fashion asks *gender* and *occasion* — each
  wired to a real filter, not generic filler.
- **Explainable by design.** Every card shows a contribution breakdown
  (semantic / category / quality / popularity) plus grounded reasons.
- **Real cover art**, keyless: iTunes (music), AniList (anime), native covers
  (books, games, board games, fashion), TMDB (movies, when a key is provided).
- **4 languages with RTL** — English, Español, **فارسی, العربية** — including
  translated questions, options and reasons.
- **Two-stage semantics** — Sentence-Transformers embeddings + FAISS retrieval,
  weighted scoring, and MMR diversity re-ranking.
- Plus a full **movie ML pipeline** (SVD + Neural CF + LightGBM Learning-to-Rank +
  SHAP explanations) for the known-user story — see [notebooks](notebooks/).

## 🧭 Architecture

```mermaid
flowchart LR
    U["User"] --> ON["Onboarding<br/>questions"]
    ON --> PROF["Preference profile<br/>(embedding + filters)"]
    PROF --> RET["Retrieval<br/>FAISS ANN"]
    RET --> FIL["Domain filters<br/>players · gender · format …"]
    FIL --> SC["Weighted score<br/>semantic + category + quality + popularity"]
    SC --> MMR["MMR<br/>diversity re-rank"]
    MMR --> EXP["Explainability<br/>contribution % + reasons"]
    EXP --> R["Top-k"]

    subgraph Backend["FastAPI"]
        RET
        FIL
        SC
        MMR
        EXP
    end
```

Each domain plugs into the shared engine by providing a standardized catalog
(`item_id, title, subtitle, text, categories, year, popularity, quality,
image_url, attributes`), onboarding questions, and optional filters.

```mermaid
flowchart TD
    REG["Domain registry"] --> M["🎬 Movies"]
    REG --> B["📚 Books"]
    REG --> G["🎮 Games"]
    REG --> BG["🎲 Board Games"]
    REG --> A["🍿 Anime"]
    REG --> MU["🎵 Music"]
    REG --> F["👗 Fashion"]
    M & B & G & BG & A & MU & F --> ENG["DomainEngine<br/>embed · index · score · explain"]
```

## 🗂️ The domains

| Domain | Data source | Catalog | Covers | Tailored questions |
|---|---|---|:--:|---|
| 🎬 Movies | MovieLens 25M + TMDB | ~33k | TMDB\* | genre · mood · era · popularity |
| 📚 Books | goodbooks-10k | 10k | ✅ native | genre · mood · era · popularity |
| 🎮 Games | Steam dataset | 12k | ✅ native | genre · **play mode** · era · mood |
| 🎲 Board Games | BoardGameGeek (TidyTuesday) | 8k | ✅ native | **players** · **play time** · theme · mood |
| 🍿 Anime | MyAnimeList | 17k | ✅ AniList | genre · **format** · era · mood |
| 🎵 Music | Spotify Tracks | 72k | ✅ iTunes | genre · mood · popularity |
| 👗 Fashion | Fashion Product Images | 8k | ✅ native | **gender** · category · **occasion** · style |

<sub>\* Movie posters use TMDB when a free `TMDB_API_KEY` is set; otherwise an elegant gradient card is shown.</sub>

## 📊 Evaluation

The movie ranking pipeline is evaluated with the standard **sampled-negatives**
protocol (each user's held-out movie ranked against 99 sampled negatives), on
2,000 users. The **Hybrid + Learning-to-Rank** model dominates both baselines:

| Model | HitRate@10 | NDCG@10 | MRR |
|---|:--:|:--:|:--:|
| Content-only | 0.190 | 0.091 | 0.085 |
| Collaborative (Neural CF) | 0.493 | 0.302 | 0.261 |
| **Hybrid + LightGBM LTR** | **0.816** | **0.510** | **0.426** |

![Ranking evaluation](reports/figures/ranking_eval.png)

The hybrid ranker roughly **doubles** collaborative filtering and lifts
content-only by ~4× — the payoff of combining complementary signals in the
two-stage *retrieval → ranking* design. Reproduce with:

```bash
python -m src.evaluation      # writes data/processed/evaluation.json + logs to MLflow
```

## 🛠️ Tech stack

- **ML / retrieval:** Sentence-Transformers (`all-MiniLM-L6-v2`), FAISS, scikit-learn, NumPy, pandas
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Frontend:** Next.js 14 (App Router), TypeScript, Tailwind CSS — i18n + RTL
- **Movie pipeline (notebooks):** PyTorch (Neural CF), scikit-surprise (SVD), LightGBM (LTR), SHAP, MLflow
- **Tooling:** pytest, ruff, black, GitHub Actions

## 📈 Observability

A live monitoring dashboard (`/stats`, backed by `GET /api/stats`) tracks request
volume, latency (avg / p95), cache hit-ratio and the most-requested domains —
recommendations are cached (Redis with in-memory fallback) so repeat answers
return in **~3 ms**.

![Live monitoring dashboard](reports/figures/monitoring.png)

## 📦 Repository

```
affinia/
├── api/                 FastAPI app (+ static image serving)
├── src/
│   ├── domains/         base engine + registry + 7 domains + image providers
│   └── …                movie ML pipeline (preprocessing → features → content →
│                        collaborative → retrieval → ranking → explainability)
├── web/                 Next.js frontend (i18n, RTL, onboarding, results)
├── notebooks/           EDA + content + collaborative + hybrid (executed)
├── scripts/             build_artifacts.py (precompute all domain indexes)
├── tests/               48 unit tests
├── Dockerfile           single-container (API + web) for self-host / HF Spaces
└── docker-compose.yml
```

## 🚀 Run it locally

Requires **Python 3.10** and **Node 18+**.

```bash
# 1) Python deps
python -m venv .venv && .venv\Scripts\activate      # Windows (use source on *nix)
pip install -r requirements.txt

# 2) Build every domain's catalog + FAISS index (downloads the source datasets;
#    first run is slow, afterwards everything is cached)
python -m scripts.build_artifacts

# 3) Backend  (http://localhost:8000/docs)
uvicorn api.app:app --port 8000

# 4) Frontend (http://localhost:3000)
cd web && npm install && npm run dev
```

Optional: set `TMDB_API_KEY` (free) to enable real movie posters.

## 🐳 Run with Docker

```bash
docker compose up --build      # serves the whole app on http://localhost:7860
```

The image builds the Next.js frontend and runs it alongside FastAPI in one
container (Next proxies `/api` to the internal API).

## ☁️ Deploy to Hugging Face Spaces

Spaces gives a free Docker runtime with enough RAM/disk for the indexes.

1. Precompute artifacts locally: `python -m scripts.build_artifacts`.
2. Create a **Docker** Space, then push this repo (track the large artifacts —
   `models/domains/**`, `data/processed/movie_features.parquet`,
   `data/raw/{games,fashion}/catalog.parquet`, `data/raw/fashion/images/**` —
   with **git LFS**).
3. Add this front-matter to the Space's `README.md`:
   ```yaml
   ---
   title: Affinia
   sdk: docker
   app_port: 7860
   ---
   ```
4. (Optional) set `TMDB_API_KEY` as a Space secret for movie posters.

The container serves both the API and the UI on port `7860`.

## 🌐 Internationalization

English · Español · فارسی · العربية, with full **RTL** for Persian and Arabic.
UI chrome, onboarding prompts, option labels, domain names and recommendation
reasons are all localized; item titles and genre names stay in their source form.

<table>
<tr>
<td width="50%"><img src="reports/figures/landing.png" alt="Domain picker (English)" /></td>
<td width="50%"><img src="reports/figures/landing_fa.png" alt="Domain picker (Persian, RTL)" /></td>
</tr>
<tr>
<td align="center"><sub>Domain picker — English</sub></td>
<td align="center"><sub>Same page in Persian (RTL)</sub></td>
</tr>
</table>

## 🧪 Tests

```bash
pytest -q          # 48 tests
ruff check .
```

## 🗺️ Roadmap

- One-click Hugging Face Spaces deployment (the Dockerfile is ready)
- User accounts + personalization beyond the cold-start onboarding
- More domains (TV shows, podcasts, recipes)

Engine quality per domain (intra-list diversity, catalogue coverage, latency)
can be measured any time with `python -m scripts.eval_domains`.

## 📄 License

[MIT](LICENSE) © Taha Jafarnejad
