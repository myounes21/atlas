# RAG over Codebase — Design Doc

Running record of what's actually being built and why. Distinct from `architecture_principles.md` — that file holds non-negotiable constraints; this one holds concrete decisions and the options still open, so nothing made in conversation gets lost.

---

## Overview

A system that indexes multiple GitHub repos (code + docs) into a shared, locally-run set of stores, and answers natural-language questions with cited, file:line-accurate results — spanning any of the connected repos, not scoped to one. Full spec built, no scope reduction. Fully automatic after one-time GitHub connection — no manual sync commands in normal operation.

---

## Pipeline Stages

Three stages, matching standard RAG shape, with the symbol graph bridging ingestion and retrieval:

1. **Ingestion** — parse, summarize, embed, index, graph-link. Runs on initial connect and on every reindex event.
2. **Retrieval** — repo-scope resolution, hybrid search, rerank, conditional graph expansion.
3. **Generation** — synthesize a cited answer, reject uncited claims.

---

## Ingestion

Two separate parsers feeding one shared chunk shape and one shared set of downstream stores:

- **Code** — tree-sitter, chunked at AST node boundaries (function/class), one grammar per language actually present in the connected repos.
- **Docs** — structure-based (markdown headers/sections), not AST parsing.

**Oversized node handling**: if a single AST node (function/class) exceeds the embedding model's context budget, fall back to a sub-split within that node (e.g. by nested block or a fixed token window with overlap) rather than truncating silently. Sub-chunks retain the parent symbol name so citation and graph-linking still resolve to the original function/class.

Shared chunk record: `{repo, path, start_line, end_line, kind, symbol | section_title, body}`

Steps: parse → summarize (small/cheap LLM, prompt-cached) → embed (code body + summary, separately) → BM25 index → symbol graph edges (imports/calls/inheritance, code only) → incremental diff on every reindex trigger (content-hash per chunk; unchanged chunks skipped).

---

## Retrieval

1. **Repo-scope resolution** — cheap classification step (or explicit CLI flag) determines whether the query targets a specific repo or genuinely spans repos. Most real questions are repo-scoped; searching everything by default adds retrieval noise for no benefit. CLI supports explicit override: `code-rag ask --repo atticus "..."`.
2. **Hybrid search** — dense + BM25 fired in parallel → merge/dedupe.
3. **Rerank** — cross-encoder reranks merged results.
4. **Conditional symbol graph expansion** — only when rerank confidence is low or the query needs cross-file/cross-repo relational reasoning, not on every query.
   - **Confidence threshold is not assumed, it's calibrated.** Cross-encoder scores aren't calibrated out of the box, so "low confidence" is defined empirically: run the reranker over the held-out eval question set (see Testing), inspect the score distribution, and set the expansion threshold from that distribution rather than picking a number by eye. Revisit the threshold whenever the eval harness flags drift.
5. Top-k passed to generation.

Query agent structured as a graph (LangGraph) with real conditional routing, not a fixed linear chain.

---

## Generation

Synthesizer LLM answers using only the reranked/expanded chunks in context, required to cite every claim as `repo/path:start-end`. Post-filter strips or rejects any claim missing a valid anchor before the answer is returned.

---

## Storage

- **Vector store**: Qdrant or pgvector — both free, open-source, self-hosted; interchangeable, no cost pressure either way.
- **Keyword index**: Tantivy — free, open-source.
- **Symbol graph**: **kuzu (embedded), practical default.** Runs in-process, no separate container in the Docker Compose stack, no service to boot or health-check — consistent with the "runs locally, minimal ops" goal. Neo4j (Community self-hosted, or AuraDB free tier) remains an option only if Cypher tooling or graph visualization becomes specifically useful later; not chosen by default.

---

## Model & Tool Stack — OPEN, free / free-trial only, no default locked in

Constraint: every option below must be free or free-trial. No tool is picked as the default — decide at implementation time based on what's actually easiest to run.

| Role | Candidate options |
|---|---|
| Embedding | nomic-embed-code-v1.5 (self-hosted, free) · bge-code-v1 (self-hosted, free) · Voyage-code-3 (hosted, free trial credits) |
| Reranker | bge-reranker-v2-gemma-2b (self-hosted, free) · Cohere rerank-3 (hosted, free-tier/trial calls) |
| Graph DB | kuzu (embedded, free) — default, see Storage · Neo4j Community (self-hosted, free) · Neo4j AuraDB (hosted, free tier) |
| Summarizer LLM | any cheap/fast model — self-hosted small model or a low-cost API tier, left open |
| Synthesizer LLM | whichever Claude tier is available, or a self-hosted open model, left open |

Note: hosted free-trial options (Voyage, Cohere, AuraDB) have terms that change — check current limits before committing to one for the long run.

---

## GitHub Integration

- **GitHub App**, not a personal access token + manual per-repo webhooks. Installed once at the account level.
- Events subscribed: `push`, `repository.created`, `repository.deleted`.
- Repo discovery, indexing, reindexing, and add/remove are all event-driven from there — the one manual step is granting the App access.
- **Catch-up sync** on listener startup, closing any gap from downtime before relying on live events going forward.

### Listener hosting — OPEN, free / free-trial only

- Cloudflare Tunnel from a local always-on machine (free, no expiry)
- Free-tier cloud host (e.g. Oracle Cloud Always Free, Fly.io free allowance, Render free web service) — check current terms before committing, free tiers change

---

## Runtime

Docker Compose stack, runs locally (or on whichever free host is chosen for the listener). No paid hosted service required for the core system.

---

## CLI / UI

- **CLI first** — `code-rag ask "..."`, with `--repo` for explicit scope override. This is where the technical differentiation lives; no UI needed to prove it.
- **Thin read-only status dashboard, later** — per-repo last-sync time, index freshness. Not a full interactive UI. Exists to make the "always-on, automatically fresh" pitch visible, not to replace the CLI.

---

## Testing

- **Unit/integration** — deterministic, pass/fail, run every commit, against a small purpose-built fixture repo (known symbols, known imports, known expected boundaries) — never against real/live repos.
- **Eval harness** — MRR@10, nDCG@10, citation faithfulness against a held-out question set. Not pass/fail — a score, run on a recurring schedule, with drift beyond a threshold treated as a regression. Built early enough to inform the rerank-confidence threshold and to give quantitative signal on retrieval quality while later pipeline stages are still being built, not just at the end (see Build Order).

---

## Build Order

1. Ingestion walker (tree-sitter parse → chunk records, with oversized-node fallback split)
2. Chunk summarizer
3. Embedding pool
4. BM25 index
5. Symbol graph (kuzu)
6. Query agent (LangGraph: repo-scope → retrieve → rerank → synth, conditional routing)
7. **Eval harness (lightweight, small held-out question set)** — moved up from end of build order so retrieval quality has quantitative signal while the rest of the pipeline is still being built, and so the rerank-confidence threshold can be calibrated rather than eyeballed.
8. Citation enforcement
9. Incremental reindex
10. GitHub App + webhook listener + catch-up sync
11. Eval harness — full version (expanded question set, scheduled drift tracking)
12. Status dashboard (UI)
