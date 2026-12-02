# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 |
|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 32 | 132 | 2% | 0.41 | 0.25 | 0.36 | 0.39 | 0.28 | 0.52 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 |
|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 21 | 107 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 |
|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 48 | 162 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 11 | 12 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 |
|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 23 | 70 | 0% | – | – | – | – | – | – |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 |
|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.50 | 17 | 4% | 0.70 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 |
|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 31 | 124 | 0% | – | – | – | – | – | – |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.05 | 5.67 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 |
|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 76 | 117 | 0% | – | – | – | – | – | – |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 18 | 108 | 10% | 0.61 | 0.52 | 0.47 | 0.67 | 0.32 | 0.76 | 100% |

# Wins and losses against all three backends
