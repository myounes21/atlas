"""Eval harness. Not pass/fail -- a score.

Metrics: MRR@10, nDCG@10, citation faithfulness, against the held-out
question set in eval/questions/.

Built early (step 7 in build order, right after the query agent) as a
lightweight version so retrieval quality has quantitative signal while
later pipeline stages are still being built, and so the rerank-confidence
threshold in retrieval/graph_expansion.py can be calibrated rather than
eyeballed. Expanded later (step 11) into a scheduled run with drift
tracking -- drift beyond a threshold is treated as a regression.
"""
