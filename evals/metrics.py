"""Precision and recall at K, plus the no-answer and partially-judged variants.

Definitions used throughout:
  P@K = relevant results in the top K / K
        (a system that returns fewer than K results is still divided by K)
  R@K = relevant results in the top K / all relevant results for the query
  capped R@K = relevant in top K / min(K, all relevant)
        (1.0 means "as good as possible at this K"; useful when a query has more answers than K)
"""

from statistics import mean


def precision_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    return sum(1 for pid in ranked[:k] if pid in relevant) / k


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float | None:
    if not relevant:
        return None
    return sum(1 for pid in ranked[:k] if pid in relevant) / len(relevant)


def capped_recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float | None:
    if not relevant:
        return None
    return sum(1 for pid in ranked[:k] if pid in relevant) / min(k, len(relevant))


def judged_precision_at_k(ranked: list[str], judgments: dict[str, bool], k: int) -> tuple[float | None, float]:
    """Precision over judged results only, and the share of the top K that has a judgment.

    For sample queries we only know labels for results someone has judged. Unjudged results
    are left out of precision rather than assumed wrong; coverage tells you how much to trust it.
    """
    top = ranked[:k]
    judged = [pid for pid in top if pid in judgments]
    coverage = len(judged) / len(top) if top else 1.0
    if not judged:
        return None, coverage
    return sum(judgments[pid] for pid in judged) / len(judged), coverage


def mean_or_none(values) -> float | None:
    values = [v for v in values if v is not None]
    return mean(values) if values else None
