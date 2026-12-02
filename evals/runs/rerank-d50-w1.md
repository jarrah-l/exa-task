# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 34 | 118 | 2% | 0.41 | 0.25 | 0.36 | 0.39 | 0.28 | 0.52 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 80 | 160 | 2% | 0.50 | 0.31 | 0.40 | 0.42 | 0.28 | 0.53 | 48 | 57 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 80 | 162 | 2% | 0.50 | 0.30 | 0.40 | 0.43 | 0.28 | 0.53 | 48 | 57 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 81 | 173 | 2% | 0.45 | 0.28 | 0.38 | 0.40 | 0.27 | 0.52 | 49 | 62 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 79 | 184 | 2% | 0.54 | 0.32 | 0.42 | 0.45 | 0.29 | 0.54 | 48 | 57 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 81 | 170 | 2% | 0.44 | 0.24 | 0.37 | 0.40 | 0.26 | 0.50 | 48 | 58 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 83 | 183 | 2% | 0.51 | 0.31 | 0.42 | 0.43 | 0.28 | 0.53 | 49 | 63 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 99 | 224 | 2% | 0.52 | 0.30 | 0.43 | 0.44 | 0.28 | 0.53 | 58 | 77 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 84 | 197 | 2% | 0.51 | 0.30 | 0.41 | 0.42 | 0.28 | 0.54 | 51 | 76 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 92 | 233 | 2% | 0.53 | 0.33 | 0.42 | 0.44 | 0.28 | 0.53 | 55 | 75 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 86 | 174 | 2% | 0.41 | 0.24 | 0.34 | 0.36 | 0.26 | 0.49 | 51 | 70 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 84 | 194 | 2% | 0.48 | 0.29 | 0.39 | 0.42 | 0.28 | 0.54 | 50 | 68 | 0% | 0.00000 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 85 | 218 | 2% | 0.55 | 0.34 | 0.44 | 0.46 | 0.30 | 0.57 | 51 | 70 | 0% | 0.00000 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 19 | 115 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 49 | 167 | 1% | 0.70 | 0.66 | 0.52 | 0.81 | 0.34 | 0.88 | 25 | 59 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 50 | 167 | 1% | 0.71 | 0.67 | 0.53 | 0.81 | 0.34 | 0.88 | 24 | 54 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 49 | 164 | 1% | 0.71 | 0.67 | 0.53 | 0.81 | 0.34 | 0.89 | 24 | 56 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 49 | 162 | 1% | 0.72 | 0.67 | 0.53 | 0.82 | 0.34 | 0.88 | 25 | 55 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 47 | 169 | 1% | 0.72 | 0.67 | 0.53 | 0.82 | 0.34 | 0.89 | 24 | 56 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 49 | 167 | 1% | 0.71 | 0.67 | 0.53 | 0.82 | 0.34 | 0.89 | 24 | 56 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 51 | 181 | 1% | 0.71 | 0.67 | 0.53 | 0.81 | 0.34 | 0.89 | 23 | 61 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 52 | 183 | 1% | 0.72 | 0.67 | 0.53 | 0.81 | 0.34 | 0.89 | 26 | 59 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 54 | 186 | 1% | 0.71 | 0.67 | 0.53 | 0.82 | 0.34 | 0.89 | 26 | 66 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 50 | 180 | 1% | 0.70 | 0.66 | 0.52 | 0.81 | 0.34 | 0.89 | 24 | 60 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 52 | 177 | 1% | 0.72 | 0.67 | 0.53 | 0.82 | 0.34 | 0.88 | 25 | 61 | 0% | 0.00000 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 47 | 171 | 1% | 0.71 | 0.67 | 0.53 | 0.81 | 0.34 | 0.89 | 26 | 60 | 0% | 0.00000 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 45 | 173 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 63 | 175 | 0% | 0.71 | 0.42 | 0.61 | 0.64 | 0.44 | 0.79 | 5.50 | 24 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 58 | 166 | 0% | 0.71 | 0.42 | 0.62 | 0.65 | 0.43 | 0.78 | 4.00 | 21 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 58 | 170 | 0% | 0.72 | 0.42 | 0.63 | 0.65 | 0.44 | 0.79 | 4.60 | 28 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 58 | 191 | 0% | 0.75 | 0.44 | 0.63 | 0.66 | 0.44 | 0.79 | 4.30 | 20 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 57 | 189 | 0% | 0.75 | 0.44 | 0.65 | 0.66 | 0.45 | 0.81 | 4.20 | 19 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 66 | 190 | 0% | 0.72 | 0.43 | 0.64 | 0.67 | 0.44 | 0.81 | 5.60 | 21 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 58 | 175 | 0% | 0.71 | 0.43 | 0.63 | 0.66 | 0.44 | 0.79 | 4.20 | 20 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 63 | 198 | 0% | 0.71 | 0.43 | 0.62 | 0.66 | 0.46 | 0.81 | 5.40 | 23 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 60 | 188 | 0% | 0.71 | 0.42 | 0.63 | 0.66 | 0.44 | 0.80 | 4.80 | 21 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 64 | 198 | 0% | 0.71 | 0.42 | 0.62 | 0.65 | 0.44 | 0.80 | 4.70 | 21 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 62 | 185 | 0% | 0.73 | 0.43 | 0.66 | 0.68 | 0.44 | 0.78 | 4.60 | 21 | 0% | 0.00000 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 61 | 181 | 0% | 0.72 | 0.41 | 0.63 | 0.65 | 0.45 | 0.80 | 4.60 | 20 | 0% | 0.00000 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 11 | 13 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 11 | 13 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 14 | 16 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 12 | 14 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 16 | 22 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 14 | 18 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 24 | 71 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 39 | 102 | 0% | – | – | – | – | – | – | 19 | 24 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 49 | 95 | 0% | – | – | – | – | – | – | 21 | 27 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 49 | 97 | 0% | – | – | – | – | – | – | 21 | 26 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 49 | 100 | 0% | – | – | – | – | – | – | 21 | 29 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 43 | 90 | 0% | – | – | – | – | – | – | 19 | 29 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 46 | 90 | 0% | – | – | – | – | – | – | 20 | 26 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 46 | 93 | 0% | – | – | – | – | – | – | 20 | 23 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 52 | 121 | 0% | – | – | – | – | – | – | 21 | 29 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 54 | 91 | 0% | – | – | – | – | – | – | 21 | 27 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 47 | 96 | 0% | – | – | – | – | – | – | 20 | 28 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 51 | 106 | 0% | – | – | – | – | – | – | 20 | 29 | 0% | 0.00000 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 41 | 99 | 0% | – | – | – | – | – | – | 20 | 28 | 0% | 0.00000 |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 3.90 | 16 | 4% | 0.70 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 12 | 66 | 4% | 0.70 | 0.71 | 0.51 | 0.85 | 0.32 | 0.90 | 12 | 49 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 14 | 56 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 7.85 | 47 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 14 | 54 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 11 | 43 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 18 | 49 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 11 | 39 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 14 | 58 | 4% | 0.71 | 0.71 | 0.51 | 0.85 | 0.32 | 0.91 | 11 | 42 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 17 | 64 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 12 | 49 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 15 | 56 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 12 | 44 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 15 | 63 | 4% | 0.72 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 13 | 48 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 21 | 63 | 4% | 0.71 | 0.71 | 0.51 | 0.85 | 0.32 | 0.90 | 16 | 43 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 21 | 69 | 4% | 0.70 | 0.70 | 0.51 | 0.84 | 0.32 | 0.90 | 14 | 49 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 14 | 61 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 16 | 45 | 0% | 0.00000 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 12 | 53 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 8.70 | 41 | 0% | 0.00000 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 33 | 128 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 80 | 184 | 0% | – | – | – | – | – | – | 47 | 60 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 79 | 197 | 0% | – | – | – | – | – | – | 46 | 57 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 78 | 183 | 0% | – | – | – | – | – | – | 45 | 57 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 78 | 182 | 0% | – | – | – | – | – | – | 45 | 58 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 80 | 197 | 0% | – | – | – | – | – | – | 46 | 61 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 82 | 200 | 0% | – | – | – | – | – | – | 46 | 58 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 93 | 223 | 0% | – | – | – | – | – | – | 48 | 68 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 81 | 209 | 0% | – | – | – | – | – | – | 46 | 65 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 86 | 239 | 0% | – | – | – | – | – | – | 48 | 73 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 86 | 207 | 0% | – | – | – | – | – | – | 47 | 65 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 82 | 210 | 0% | – | – | – | – | – | – | 47 | 65 | 0% | 0.00000 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 82 | 205 | 0% | – | – | – | – | – | – | 47 | 64 | 0% | 0.00000 |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 3.70 | 4.01 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 3.80 | 4.21 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 3.80 | 4.21 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 3.80 | 4.21 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 3.70 | 4.13 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 5.30 | 6.52 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 3.85 | 4.11 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 3.90 | 4.51 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 3.70 | 4.44 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 4.45 | 9.24 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 4.60 | 5.30 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 3.80 | 4.39 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 3.80 | 5.39 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 76 | 116 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 146 | 175 | 0% | – | – | – | – | – | – | 50 | 58 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 131 | 184 | 0% | – | – | – | – | – | – | 48 | 54 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 139 | 187 | 0% | – | – | – | – | – | – | 50 | 60 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 138 | 187 | 0% | – | – | – | – | – | – | 48 | 56 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 134 | 180 | 0% | – | – | – | – | – | – | 49 | 55 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 138 | 178 | 0% | – | – | – | – | – | – | 50 | 56 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 141 | 185 | 0% | – | – | – | – | – | – | 49 | 59 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 146 | 200 | 0% | – | – | – | – | – | – | 52 | 57 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 147 | 184 | 0% | – | – | – | – | – | – | 52 | 68 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 145 | 212 | 0% | – | – | – | – | – | – | 52 | 61 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 142 | 184 | 0% | – | – | – | – | – | – | 51 | 62 | 0% | 0.00000 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 142 | 191 | 0% | – | – | – | – | – | – | 51 | 68 | 0% | 0.00000 |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 16 | 114 | 10% | 0.61 | 0.52 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 | 48 | 164 | 10% | 0.63 | 0.54 | 0.48 | 0.68 | 0.32 | 0.77 | 100% | 29 | 59 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 | 48 | 165 | 10% | 0.64 | 0.55 | 0.48 | 0.69 | 0.32 | 0.77 | 100% | 28 | 55 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 | 47 | 165 | 10% | 0.62 | 0.54 | 0.48 | 0.68 | 0.31 | 0.76 | 100% | 27 | 57 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 | 48 | 161 | 10% | 0.66 | 0.56 | 0.49 | 0.69 | 0.32 | 0.77 | 100% | 29 | 55 | 0% | 0.00000 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 | 47 | 168 | 10% | 0.62 | 0.52 | 0.48 | 0.68 | 0.32 | 0.76 | 100% | 28 | 56 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 | 49 | 164 | 10% | 0.64 | 0.55 | 0.49 | 0.69 | 0.32 | 0.77 | 100% | 29 | 57 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 w1 | 49 | 186 | 10% | 0.64 | 0.55 | 0.49 | 0.69 | 0.32 | 0.77 | 100% | 29 | 66 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 | 51 | 177 | 10% | 0.65 | 0.55 | 0.49 | 0.68 | 0.32 | 0.77 | 100% | 29 | 63 | 0% | 0.00000 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 | 54 | 188 | 10% | 0.65 | 0.55 | 0.49 | 0.69 | 0.32 | 0.77 | 100% | 30 | 70 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 | 50 | 178 | 10% | 0.60 | 0.52 | 0.46 | 0.66 | 0.31 | 0.76 | 100% | 28 | 63 | 0% | 0.00000 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 | 50 | 174 | 10% | 0.64 | 0.54 | 0.49 | 0.69 | 0.32 | 0.77 | 100% | 29 | 62 | 0% | 0.00000 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 | 47 | 172 | 10% | 0.66 | 0.56 | 0.50 | 0.70 | 0.33 | 0.78 | 100% | 29 | 63 | 0% | 0.00000 |

# Wins and losses against all three backends

## role_semantic

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Rozi Harris · Principal Product Development @ Embedded Artistry  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.30: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✗ Kate Ostrovskaya · Strategic Customer Success @ Asana  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Annika Miller · Visual Designer @ St. Ignatius College Preparatory  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.30: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✗ Holly Roland · Advisory Partner @ Cota Capital; ✗ Isis Guerrero · Distributor Account Coordinator @ Allbirds  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Rozi Harris · Principal Product Development @ Embedded Artistry  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.30: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✗ Cindy Cooley · Impact Coach @ TechWomen; ✗ Isis Guerrero · Distributor Account Coordinator @ Allbirds  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Stephen Huang · Sr. Manager, GTM Planning & Execution @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ Brad Puder · Lead Product Manager, AI @ Rad AI; ✗ David Temkin · Product Development Consultant @ Self-employed  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.30: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✗ Cindy Cooley · Impact Coach @ TechWomen; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✗ Heather Ryan · Principal Recruiter @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Brad Puder · Lead Product Manager, AI @ Rad AI  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.50: "design leaders at Airbnb"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✓ Denise Zocchi · Lead Design Program Manager @ Airbnb; ✗ Blythe Barger · Executive Producer @ Airbnb; ✗ Katie Cornell · Content Operations Lead @ Airbnb  
  all three: ✓ Julian Croman · Art Director, Photo @ Airbnb; ✗ John Espey · Lead Technical Producer @ Airbnb; ✓ Denise Zocchi · Lead Design Program Manager @ Airbnb

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Rozi Harris · Principal Product Development @ Embedded Artistry  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.30: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✗ Cindy Cooley · Impact Coach @ TechWomen  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=mongodb/rerank-3@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Rozi Harris · Principal Product Development @ Embedded Artistry  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.20: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✗ Cindy Cooley · Impact Coach @ TechWomen  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Rozi Harris · Principal Product Development @ Embedded Artistry  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.30: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✗ Cindy Cooley · Impact Coach @ TechWomen; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Brad Puder · Lead Product Manager, AI @ Rad AI  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.30: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✗ Cindy Cooley · Impact Coach @ TechWomen  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✗ Rebecca Benmahdi · Senior Executive Assistant to the Chief People Officer @ Okta; ✗ Anu Jain · Founder & Principal Designer @ Atelier Oleana; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ Brad Puder · Lead Product Manager, AI @ Rad AI  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.50: "design leaders at Airbnb"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✓ Denise Zocchi · Lead Design Program Manager @ Airbnb; ✗ Betty Tso · Growth Marketing Lead @ Airbnb; ✗ Roger Wong · Product Lead @ Airbnb  
  all three: ✓ Julian Croman · Art Director, Photo @ Airbnb; ✗ John Espey · Lead Technical Producer @ Airbnb; ✓ Denise Zocchi · Lead Design Program Manager @ Airbnb

### vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Hao Huang · Engineering Lead @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta
- **losse** -1.00: "ex-Apple design leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ David Temkin · Product Development Consultant @ Self-employed; ✗ Rozi Harris · Principal Product Development @ Embedded Artistry  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.50: "design leaders at Airbnb"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✓ Denise Zocchi · Lead Design Program Manager @ Airbnb; ✗ Blythe Barger · Executive Producer @ Airbnb; ✗ Roger Wong · Product Lead @ Airbnb  
  all three: ✓ Julian Croman · Art Director, Photo @ Airbnb; ✗ John Espey · Lead Technical Producer @ Airbnb; ✓ Denise Zocchi · Lead Design Program Manager @ Airbnb

### vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 (R@5)
- **win** +0.67: "design leaders at Autodesk"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✓ Christiana Lackner · Chief of Staff Design Operations @ Autodesk; ✓ Catherine Winfield · Vice President, Product Management & Design, Digital Growth Experience @ Autodesk; ✗ Anifer Pita · Senior Creative Strategist @ Autodesk  
  all three: ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk; ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta
- **losse** -0.67: "ex-Apple design leaders"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ Rozi Harris · Principal Product Development @ Embedded Artistry; ✗ Michelle Paull · Fractional Executive & Strategic Operator @ Yet Studio  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.20: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✓ Carrie Parks · Software Digital Platforms US Security Technical Sales Director @ Microsoft; ✗ Holly Roland · Advisory Partner @ Cota Capital  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

## synthetic company/graph

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 (R@5)
- **win** +0.09: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✓ inVest Ventures · Venture Capital and Private Equity Principals; ✗ You.com · Software Development; ✓ PeopleTech Partners · Technology, Information and Internet  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✗ Midjourney · Research Services; ✗ Ridecell · Technology, Information and Internet; ✗ Polycam · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✓ Corelight · Computer and Network Security; ✓ Salesforce · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✓ Corelight · Computer and Network Security; ✗ Treez Inc. · Software Development; ✓ Salesforce · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✗ Uber · Internet Marketplace Platforms; ✗ Vercel · Software Development; ✗ Square · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✓ Corelight · Computer and Network Security  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✗ Echelon AI · Software Development; ✗ Salesforce · Software Development; ✗ Armada · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 (R@5)
- **win** +0.04: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✓ Nextdoor · Technology, Information and Internet; ✗ You.com · Software Development; ✓ Coffee Meets Bagel · Consumer Services  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development
- **losse** -0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✗ Streak · Software Development; ✓ People.ai · Software Development; ✗ LiveRamp · Advertising Services  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development

### vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 (R@5)
- **win** +0.14: "companies with ex-New Relic, Inc. people on staff"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✓ Displai · Software Development; ✓ KB&A Accounting · Accounting; ✓ Vercel · Software Development  
  all three: ✗ Zendesk · Software Development; ✓ Dropbox · Software Development; ✓ PagerDuty · Software Development
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✓ Mercury · Financial Services; ✓ Databricks · Software Development; ✓ Autodesk · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.05: "companies that hired former Dropbox employees"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✓ Databricks · Software Development; ✓ Reducto · Software Development; ✗ SVCI - Silicon Valley CISO Investments · Financial Services  
  all three: ✓ Uber · Internet Marketplace Platforms; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.04: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✗ Unity · Software Development; ✓ inVest Ventures · Venture Capital and Private Equity Principals; ✗ Pipedream · Technology, Information and Internet  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 (R@5)
- **win** +0.20: "companies with ex-UCLA people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✗ Cruise · Motor Vehicle Manufacturing; ✗ Skyline Construction · Construction; ✓ Global Brain Health Institute (GBHI) · Education Management  
  all three: ✗ Wells Fargo · Financial Services; ✗ DoorDash · Software Development; ✗ Airbnb · Software Development
- **win** +0.04: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✓ inVest Ventures · Venture Capital and Private Equity Principals; ✗ Superhuman · Software Development; ✓ PeopleTech Partners · Technology, Information and Internet  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✗ Databricks · Software Development; ✓ Salesforce · Software Development; ✓ Corelight · Computer and Network Security  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.14: "companies with ex-New Relic, Inc. people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✓ PagerDuty · Software Development; ✓ Vercel · Software Development; ✗ Zendesk · Software Development  
  all three: ✗ Zendesk · Software Development; ✓ Dropbox · Software Development; ✓ PagerDuty · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3@50 w1 (R@5)
- **win** +0.20: "companies with ex-UCLA people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✗ OpenAI · Research Services; ✗ General Catalyst · Venture Capital and Private Equity Principals; ✗ DivcoWest · Real Estate  
  all three: ✗ Wells Fargo · Financial Services; ✗ DoorDash · Software Development; ✗ Airbnb · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✗ Docusign · Software Development; ✓ Corelight · Computer and Network Security; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✗ Handshake · Software Development; ✗ Scale AI · Software Development; ✓ Crescer AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 (R@5)
- **win** +0.20: "companies with ex-UCLA people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✗ DivcoWest · Real Estate; ✗ Cruise · Motor Vehicle Manufacturing; ✗ Hive · Software Development  
  all three: ✗ Wells Fargo · Financial Services; ✗ DoorDash · Software Development; ✗ Airbnb · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✗ Databricks · Software Development; ✓ Corelight · Computer and Network Security; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✗ Armada · Software Development; ✓ Crescer AI · Software Development; ✗ Scale AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✓ Salesforce · Software Development; ✗ Harvey · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✓ AgileMD · Hospitals and Health Care; ✗ Doximity · Software Development; ✗ Square · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 (R@5)
- **win** +0.04: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✗ You.com · Software Development; ✓ inVest Ventures · Venture Capital and Private Equity Principals; ✗ Everwise · Software Development  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✗ Gusto · Software Development; ✗ Harvey · Software Development; ✓ Salesforce · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✗ Doximity · Software Development; ✗ Handshake · Software Development; ✓ AgileMD · Hospitals and Health Care  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✓ Noon · Software Development; ✗ Gusto · Software Development; ✗ Harvey · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 (R@5)
- **win** +0.09: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✓ Nextdoor · Technology, Information and Internet; ✓ PeopleTech Partners · Technology, Information and Internet; ✓ Dolby Laboratories · Computers and Electronics Manufacturing  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development
- **losse** -0.33: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Gusto · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✗ Headquarters Health · Technology, Information and Internet; ✓ Crescer AI · Software Development; ✗ Handshake · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

## synthetic person/graph

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✓ Edward Kwong · ASO @ Uber; ✗ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Kerry O'Brien · Partner @ MV Technology Partners  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 w1: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Catherine Porto · Associate @ Keker, Van Nest & Peters LLP; ✓ Ben Rothstein · Partner @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✓ Edward Kwong · ASO @ Uber; ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✗ Ryan Auffenberg · Lifecycle Marketing (Seller Engagement) @ Walmart Marketplace  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50 w1: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✗ Michelle Ybarra · Partner @ Keker & Van Nest; ✓ Ben Rothstein · Partner @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✓ Edward Kwong · ASO @ Uber; ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✗ Ryan Auffenberg · Lifecycle Marketing (Seller Engagement) @ Walmart Marketplace  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✗ Jeevan Kalanithi · CEO @ OpenSpace  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50 w1: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Dylan Welter · Senior Manager, Design Operations @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✓ Edward Kwong · ASO @ Uber; ✗ Ryan Auffenberg · Lifecycle Marketing (Seller Engagement) @ Walmart Marketplace  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Melvin Mallari · Software Engineer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50 w1: ✓ Catherine Porto · Associate @ Keker, Van Nest & Peters LLP; ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Ben Rothstein · Partner @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1 (R@5)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✗ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✗ Ryan Auffenberg · Lifecycle Marketing (Seller Engagement) @ Walmart Marketplace; ✗ Jared Sires · GTM @ Anthropic  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.25: "former Lockheed Martin employees"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✓ Albert Pham · Staff Technical Program Manager @ Cruise; ✓ Chad Junio-Pugh · Staff Project Engineer @ Wisk; ✓ Ian Sagabaen · User Experience Designer @ Google  
  all three: ✗ Jeffry Jacob · Senior Director, Head of Corporate FP&A @ Autodesk; ✗ Brian Marchiel, CFP® · Chief Product Officer @ MyVest; ✓ Albert Pham · Staff Technical Program Manager @ Cruise
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Melvin Mallari · Software Engineer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50 w1: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ben Rothstein · Partner @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✗ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Edward Kwong · ASO @ Uber  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 w1: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ 🤿 Ken Mayer · Technical Lead @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-3@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✓ Edward Kwong · ASO @ Uber; ✗ Dmitriy Lyan · Founding Partner @ Aliveness Ventures  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 w1: ✓ Ben Rothstein · Partner @ Keker, Van Nest & Peters LLP; ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Catherine Porto · Associate @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✓ Edward Kwong · ASO @ Uber; ✗ Dmitriy Lyan · Founding Partner @ Aliveness Ventures  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Kelsey Honz · Manager, Talent (Product) @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 w1: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Samuel Serrano · Software Engineer Technical Lead @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✓ Edward Kwong · ASO @ Uber; ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✗ Dmitriy Lyan · Founding Partner @ Aliveness Ventures  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 w1: ✓ Ben Rothstein · Partner @ Keker, Van Nest & Peters LLP; ✓ Catherine Porto · Associate @ Keker, Van Nest & Peters LLP; ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✗ Jeevan Kalanithi · CEO @ OpenSpace  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.03: "ex-PwC alumni"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✓ Lindsey Arita · Head of Operations @ Banyan Infrastructure; ✓ Laura Guilbert · Head of Data Science & Analytics @ Mainstay; ✗ Mandy W. · Tax Partner Managing Director @ Andersen  
  all three: ✓ Sachin Chopra · Staff Product Manager @ Checkr, Inc.; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Shuyang Du · Member of Technical Staff @ OpenAI
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Melvin Mallari · Software Engineer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 w1: ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✗ Michelle Ybarra · Partner @ Keker & Van Nest; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✓ Edward Kwong · ASO @ Uber; ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✗ Ryan Auffenberg · Lifecycle Marketing (Seller Engagement) @ Walmart Marketplace  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 w1: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ 🤿 Ken Mayer · Technical Lead @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✓ Edward Kwong · ASO @ Uber; ✗ Ryan Auffenberg · Lifecycle Marketing (Seller Engagement) @ Walmart Marketplace  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kelsey Honz · Manager, Talent (Product) @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 w1: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki
