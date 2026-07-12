"""Repo-scope resolution: cheap classifier (or explicit --repo CLI flag)
decides whether a query targets one repo or genuinely spans repos.
Runs first, before hybrid search, to cut retrieval noise on the common
case of repo-scoped questions.
"""
