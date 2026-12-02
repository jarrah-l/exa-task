"""Deterministic train / held-out split of a query set.

Anyone tuning the engine tunes on "train" and reports "heldout". The split is stratified by template
(synthetic) or category (sample queries) so both halves cover every query type, and it depends only
on query ids, so it is the same on every machine. label.py writes it into the set files, freezing it.
"""

import hashlib
from collections import defaultdict

TRAIN_SHARE = 0.3


def assign_splits(queries: list[dict], train_share: float = TRAIN_SHARE) -> list[dict]:
    """Set q["split"] to "train" or "heldout" on queries that don't have one yet."""
    groups = defaultdict(list)
    for q in queries:
        groups[(q["entity_type"], q.get("template") or q.get("category"))].append(q)
    for group in groups.values():
        group.sort(key=lambda q: hashlib.sha1(q["query_id"].encode()).hexdigest())
        n_train = round(len(group) * train_share)
        for n, q in enumerate(group):
            q.setdefault("split", "train" if n < n_train else "heldout")
    return queries
