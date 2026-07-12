"""Conditional symbol graph expansion.

Only fires when rerank confidence is low or the query needs cross-file /
cross-repo relational reasoning -- not on every query. The "low confidence"
threshold is calibrated empirically from the reranker's score distribution
over the eval harness's held-out question set (see eval/harness.py), not
picked by eye. Revisit whenever eval drift is flagged.
"""
