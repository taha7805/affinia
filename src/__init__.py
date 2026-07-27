"""Hybrid Recommendation System — source package.

Two-stage architecture:
    Retrieval  →  Learning-to-Rank  →  Business Rules  →  Explainability

Modules:
    config          central YAML config loading
    logger          central logging
    preprocessing   cleaning + train/val/test split
    features        Feature Store (movie/user feature tables)
    content_based   TF-IDF + Sentence Transformers + FAISS
    collaborative   SVD + Neural CF
    retrieval       candidate generation (~50)
    ranking         LightGBM Learning-to-Rank + business rules
    hybrid          orchestration + cold-start
    evaluation      offline + online + A/B simulation
    explainability  contribution % + reasons
"""

__version__ = "0.1.0"
