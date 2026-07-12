# Architecture Principles

These principles are non-negotiable design constraints for the project. Every feature, module, service, and architectural decision must align with them. Distinct from `design_doc.md` — that file holds concrete decisions and open options; this one holds the rules those decisions must never violate.

---

## 1. No Model Provider Lock-In

Embedding model, reranker, summarizer LLM, and synthesizer LLM must each sit behind a swappable interface. Swapping any one of them must never require touching ingestion, retrieval, or generation logic outside that interface.

### Good
```
embedder = EmbeddingProvider.from_config("nomic-embed-code-v1.5")
```

### Bad
```
response = nomic_client.embed(text)  # called directly from chunker.py
```

---

## 2. Free or Free-Trial Only, No Exceptions

Every dependency — model, database, hosting — must be free or free-trial. If a candidate later drops its free tier, it is disqualified and replaced, not grandfathered in because it's already integrated. The Model & Tool Stack table in `design_doc.md` is the enforcement point for this.

---

## 3. Storage Backends Are Swappable, Not Fixed

Vector store, keyword store, and symbol graph each sit behind their own interface (`storage/vector_store.py`, `keyword_store.py`, `graph_store.py`). kuzu is the default graph backend, Qdrant/pgvector are interchangeable — but nothing outside `storage/` may import a specific backend's client directly.

---

## 4. Fully Automatic After One-Time Setup

The only manual step in normal operation is the initial GitHub App install. Indexing, reindexing, and repo add/remove must all be event-driven from webhook events. Any code path that requires a human to run a sync command is a design violation.

---

## 5. Ingestion Produces One Shared Chunk Shape

Code and docs use different parsers (tree-sitter AST vs. markdown structure), but both must emit the same chunk record: `{repo, path, start_line, end_line, kind, symbol | section_title, body}`. Every downstream store, retriever, and citation depends on this shape staying uniform regardless of source parser.

---

## 6. No Answer Without a Valid Citation Anchor

Every claim in a generated answer must resolve to a real `repo/path:start-end` anchor in the retrieved context. The citation filter is a hard post-generation gate, not a prompt-level suggestion to the synthesizer. A claim that fails the anchor check is stripped or the answer is rejected — it is never passed through unlabeled.

---

## 7. Reasoning Is Conditional, Not Constant

Expensive operations — symbol graph expansion, cross-repo search — fire only when a defined condition is met (low rerank confidence, or a query that structurally needs cross-file/cross-repo reasoning). The condition must be calibrated against the eval harness, not hardcoded from a guess. Firing an expensive step on every query by default is a design violation.

---

## 8. Correctness and Quality Are Separate Testing Regimes

Unit/integration tests are deterministic pass/fail, run against a fixed fixture repo, and never touch real/live repos — they check that the system does what it's supposed to do. The eval harness is a score (MRR@10, nDCG@10, citation faithfulness), run on a schedule against a held-out question set — it checks how well the system does it. Neither regime substitutes for the other.

---

## 9. Reindexing Is Incremental by Default

A reindex event must never trigger a full re-embed of every chunk in a repo. Content-hash each chunk; only changed chunks are reparsed, re-summarized, re-embedded, and re-linked. Full reindex is an explicit, rare operation, not the normal path.

---

## 10. Repo Scope Is Resolved Before Retrieval Runs

A query's repo scope (one repo vs. genuinely cross-repo) is determined before hybrid search fires, not inferred after the fact from result noise. Defaulting every query to a search across all connected repos is a design violation of this principle.

---

## 11. The Symbol Graph Bridges, It Does Not Own

The symbol graph connects ingestion output to retrieval but must not become the primary index. It supplements dense + BM25 hybrid search on demand (see Principle 7); it never replaces them as the default retrieval path.

---

## 12. Local-First, No Required Paid Service

The core system — ingestion, storage, retrieval, generation — must run fully via `docker-compose up` on a local machine or a free-tier host. Any paid hosted service is, at most, an optional swap-in behind an existing interface (Principle 1 and 3), never a requirement to run the system.

---

## 13. CLI Is the Product, UI Is a Window Into It

All functionality must be reachable and provable through the CLI alone. The status dashboard is read-only and additive — it may surface state (sync time, freshness) but must never become a required path to any capability the CLI already provides.

---

## 14. Every Non-Deterministic Step Must Be Observable

Summarization, embedding, reranking, conditional graph expansion, and synthesis are all points where behavior can silently drift. Each must log enough (inputs, scores, decisions like "expansion fired: yes/no and why") to reconstruct after the fact why a given answer was produced.

---

## 15. Drift Is a Regression, Not Noise

A drop in eval harness scores beyond a defined threshold is treated as a bug to fix, not an expected fluctuation to note and move past. This applies to retrieval metrics and citation faithfulness equally.
