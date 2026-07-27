"""Multi-domain recommendation platform.

A UI user who picks a domain and answers onboarding questions is, by definition,
a brand-new user (cold-start). Recommendation is therefore content/preference
based — which generalizes across ALL domains through one engine.

Each domain supplies a standardized catalog + onboarding questions; the shared
:class:`~src.domains.base.DomainEngine` does embedding, retrieval, weighted
scoring, diversity, and explanation.
"""
