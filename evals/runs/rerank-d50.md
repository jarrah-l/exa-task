# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 38 | 114 | 2% | 0.41 | 0.25 | 0.36 | 0.39 | 0.28 | 0.52 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 525 | 642 | 2% | 0.49 | 0.30 | 0.41 | 0.44 | 0.30 | 0.58 | 463 | 538 | 0% | 0.00018 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 578 | 746 | 2% | 0.50 | 0.31 | 0.40 | 0.44 | 0.30 | 0.58 | 526 | 604 | 0% | 0.00040 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 538 | 731 | 2% | 0.48 | 0.29 | 0.39 | 0.42 | 0.29 | 0.58 | 483 | 647 | 0% | 0.00220 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 605 | 1358 | 2% | 0.50 | 0.31 | 0.40 | 0.44 | 0.30 | 0.59 | 567 | 1232 | 0% | 0.00275 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 592 | 689 | 2% | 0.47 | 0.28 | 0.40 | 0.42 | 0.29 | 0.57 | 542 | 603 | 0% | 0.00200 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 419 | 596 | 2% | 0.52 | 0.33 | 0.40 | 0.44 | 0.29 | 0.57 | 371 | 449 | 0% | 0.00017 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 423 | 803 | 2% | 0.50 | 0.31 | 0.41 | 0.44 | 0.30 | 0.58 | 384 | 775 | 0% | 0.00044 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 394 | 483 | 2% | 0.50 | 0.31 | 0.41 | 0.45 | 0.29 | 0.57 | 348 | 408 | 0% | 0.00017 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 426 | 565 | 2% | 0.51 | 0.30 | 0.41 | 0.45 | 0.29 | 0.57 | 377 | 524 | 0% | 0.00044 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 489 | 631 | 2% | 0.42 | 0.26 | 0.36 | 0.38 | 0.28 | 0.54 | 434 | 531 | 0% | 0.00236 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 646 | 792 | 2% | 0.47 | 0.29 | 0.39 | 0.42 | 0.29 | 0.56 | 598 | 713 | 0% | 0.00236 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 688 | 971 | 2% | 0.55 | 0.35 | 0.43 | 0.46 | 0.30 | 0.58 | 636 | 922 | 0% | 0.00000 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 357 | 600 | 1% | 0.71 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 444 | 639 | 1% | 0.71 | 0.67 | 0.53 | 0.81 | 0.34 | 0.88 | 405 | 498 | 0% | 0.00012 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 458 | 671 | 1% | 0.71 | 0.67 | 0.53 | 0.82 | 0.34 | 0.88 | 427 | 563 | 0% | 0.00026 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 498 | 1312 | 1% | 0.70 | 0.66 | 0.53 | 0.81 | 0.34 | 0.89 | 460 | 1202 | 0% | 0.00220 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 534 | 1224 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.89 | 497 | 1179 | 0% | 0.00275 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 542 | 939 | 1% | 0.70 | 0.66 | 0.53 | 0.82 | 0.34 | 0.88 | 497 | 815 | 0% | 0.00200 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 374 | 550 | 1% | 0.71 | 0.66 | 0.53 | 0.82 | 0.34 | 0.88 | 330 | 460 | 0% | 0.00011 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 380 | 570 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | 343 | 465 | 0% | 0.00028 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 361 | 534 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | 319 | 445 | 0% | 0.00011 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 376 | 601 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | 335 | 494 | 0% | 0.00028 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 488 | 919 | 1% | 0.70 | 0.66 | 0.52 | 0.81 | 0.34 | 0.88 | 432 | 837 | 0% | 0.00156 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 531 | 1299 | 1% | 0.72 | 0.67 | 0.53 | 0.82 | 0.34 | 0.89 | 497 | 1226 | 0% | 0.00156 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 494 | 942 | 1% | 0.71 | 0.66 | 0.53 | 0.82 | 0.34 | 0.89 | 448 | 880 | 0% | 0.00000 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 418 | 567 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 428 | 542 | 0% | 0.73 | 0.43 | 0.63 | 0.65 | 0.44 | 0.78 | 296 | 466 | 0% | 0.00005 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 433 | 554 | 0% | 0.71 | 0.42 | 0.62 | 0.65 | 0.44 | 0.78 | 312 | 478 | 0% | 0.00012 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 470 | 665 | 0% | 0.72 | 0.42 | 0.63 | 0.65 | 0.45 | 0.79 | 376 | 481 | 0% | 0.00220 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 477 | 623 | 0% | 0.72 | 0.42 | 0.63 | 0.65 | 0.45 | 0.79 | 388 | 534 | 0% | 0.00275 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 486 | 947 | 0% | 0.73 | 0.43 | 0.64 | 0.66 | 0.45 | 0.80 | 410 | 750 | 0% | 0.00200 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 381 | 463 | 0% | 0.72 | 0.41 | 0.65 | 0.67 | 0.44 | 0.79 | 259 | 386 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 420 | 466 | 0% | 0.71 | 0.41 | 0.62 | 0.65 | 0.45 | 0.79 | 315 | 372 | 0% | 0.00013 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 367 | 451 | 0% | 0.73 | 0.42 | 0.63 | 0.65 | 0.44 | 0.79 | 280 | 336 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 349 | 487 | 0% | 0.71 | 0.40 | 0.63 | 0.65 | 0.45 | 0.80 | 254 | 407 | 0% | 0.00013 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 710 | 1052 | 0% | 0.71 | 0.41 | 0.61 | 0.65 | 0.45 | 0.80 | 563 | 870 | 0% | 0.00080 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 424 | 571 | 0% | 0.73 | 0.43 | 0.64 | 0.66 | 0.45 | 0.79 | 324 | 513 | 0% | 0.00080 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 417 | 575 | 0% | 0.73 | 0.42 | 0.64 | 0.66 | 0.45 | 0.80 | 330 | 483 | 0% | 0.00000 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 355 | 449 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 17 | 20 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 12 | 14 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 18 | 31 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 13 | 17 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 11 | 13 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 11 | 11 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 13 | 15 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 13 | 14 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 11 | 16 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 13 | 19 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 13 | 22 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 358 | 503 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 449 | 521 | 0% | – | – | – | – | – | – | 406 | 438 | 0% | 0.00010 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 490 | 557 | 0% | – | – | – | – | – | – | 441 | 499 | 0% | 0.00023 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 478 | 617 | 0% | – | – | – | – | – | – | 436 | 535 | 0% | 0.00220 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 524 | 718 | 0% | – | – | – | – | – | – | 478 | 658 | 0% | 0.00275 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 530 | 999 | 0% | – | – | – | – | – | – | 490 | 951 | 0% | 0.00200 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 373 | 435 | 0% | – | – | – | – | – | – | 321 | 391 | 0% | 0.00009 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 375 | 499 | 0% | – | – | – | – | – | – | 339 | 427 | 0% | 0.00024 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 347 | 423 | 0% | – | – | – | – | – | – | 305 | 364 | 0% | 0.00009 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 374 | 453 | 0% | – | – | – | – | – | – | 325 | 396 | 0% | 0.00024 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 424 | 800 | 0% | – | – | – | – | – | – | 382 | 722 | 0% | 0.00148 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 549 | 816 | 0% | – | – | – | – | – | – | 501 | 773 | 0% | 0.00148 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 497 | 1248 | 0% | – | – | – | – | – | – | 443 | 1224 | 0% | 0.00000 |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.40 | 417 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 326 | 502 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 313 | 474 | 0% | 0.00004 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 333 | 553 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 323 | 530 | 0% | 0.00009 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 403 | 550 | 4% | 0.70 | 0.71 | 0.51 | 0.84 | 0.32 | 0.90 | 391 | 525 | 0% | 0.00220 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 403 | 609 | 4% | 0.70 | 0.71 | 0.51 | 0.85 | 0.32 | 0.90 | 393 | 580 | 0% | 0.00275 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 435 | 873 | 4% | 0.70 | 0.70 | 0.51 | 0.85 | 0.32 | 0.90 | 428 | 885 | 0% | 0.00200 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 289 | 446 | 4% | 0.70 | 0.71 | 0.51 | 0.84 | 0.32 | 0.90 | 280 | 426 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 288 | 406 | 4% | 0.71 | 0.71 | 0.51 | 0.85 | 0.32 | 0.90 | 276 | 380 | 0% | 0.00010 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 279 | 448 | 4% | 0.71 | 0.71 | 0.51 | 0.84 | 0.32 | 0.90 | 269 | 444 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 266 | 411 | 4% | 0.71 | 0.71 | 0.51 | 0.84 | 0.32 | 0.90 | 256 | 391 | 0% | 0.00010 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 406 | 804 | 4% | 0.70 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 | 404 | 792 | 0% | 0.00057 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 375 | 1648 | 4% | 0.71 | 0.71 | 0.51 | 0.85 | 0.32 | 0.90 | 378 | 1643 | 0% | 0.00057 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 246 | 677 | 4% | 0.71 | 0.71 | 0.51 | 0.85 | 0.32 | 0.90 | 238 | 648 | 0% | 0.00000 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 396 | 816 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 512 | 690 | 0% | – | – | – | – | – | – | 448 | 498 | 0% | 0.00016 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 557 | 717 | 0% | – | – | – | – | – | – | 507 | 581 | 0% | 0.00035 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 589 | 1523 | 0% | – | – | – | – | – | – | 518 | 1348 | 0% | 0.00220 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 631 | 1596 | 0% | – | – | – | – | – | – | 574 | 1522 | 0% | 0.00275 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 589 | 861 | 0% | – | – | – | – | – | – | 531 | 662 | 0% | 0.00200 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 412 | 645 | 0% | – | – | – | – | – | – | 356 | 535 | 0% | 0.00015 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 436 | 623 | 0% | – | – | – | – | – | – | 384 | 484 | 0% | 0.00038 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 406 | 575 | 0% | – | – | – | – | – | – | 349 | 477 | 0% | 0.00015 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 427 | 711 | 0% | – | – | – | – | – | – | 364 | 620 | 0% | 0.00038 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 538 | 995 | 0% | – | – | – | – | – | – | 452 | 923 | 0% | 0.00207 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 642 | 1279 | 0% | – | – | – | – | – | – | 590 | 1143 | 0% | 0.00207 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 668 | 1032 | 0% | – | – | – | – | – | – | 589 | 1010 | 0% | 0.00000 |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 338 | 437 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 5.50 | 15 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 5.10 | 8.97 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 6.00 | 20 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 5.10 | 17 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 4.35 | 11 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 4.00 | 9.27 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 4.55 | 7.19 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 4.45 | 6.22 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 4.15 | 7.66 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 5.10 | 7.91 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 4.15 | 8.16 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 4.20 | 5.72 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 366 | 544 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 567 | 686 | 0% | – | – | – | – | – | – | 457 | 508 | 0% | 0.00022 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 614 | 670 | 0% | – | – | – | – | – | – | 515 | 553 | 0% | 0.00047 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 616 | 726 | 0% | – | – | – | – | – | – | 509 | 632 | 0% | 0.00220 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 681 | 1633 | 0% | – | – | – | – | – | – | 582 | 1512 | 0% | 0.00275 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 655 | 745 | 0% | – | – | – | – | – | – | 554 | 664 | 0% | 0.00200 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 474 | 584 | 0% | – | – | – | – | – | – | 386 | 478 | 0% | 0.00020 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 508 | 630 | 0% | – | – | – | – | – | – | 404 | 482 | 0% | 0.00052 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 481 | 524 | 0% | – | – | – | – | – | – | 378 | 420 | 0% | 0.00021 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 469 | 592 | 0% | – | – | – | – | – | – | 377 | 478 | 0% | 0.00052 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 612 | 940 | 0% | – | – | – | – | – | – | 497 | 857 | 0% | 0.00281 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 767 | 2677 | 0% | – | – | – | – | – | – | 661 | 2554 | 0% | 0.00281 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 772 | 1201 | 0% | – | – | – | – | – | – | 677 | 1108 | 0% | 0.00000 |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 336 | 578 | 10% | 0.61 | 0.52 | 0.47 | 0.66 | 0.32 | 0.75 | 100% | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 | 441 | 637 | 10% | 0.64 | 0.54 | 0.49 | 0.69 | 0.32 | 0.78 | 100% | 415 | 509 | 0% | 0.00013 |
| vector+lexical+graph rerank=cohere/rerank-5-pro@50 | 452 | 674 | 10% | 0.64 | 0.55 | 0.49 | 0.69 | 0.33 | 0.78 | 100% | 457 | 568 | 0% | 0.00028 |
| vector+lexical+graph rerank=cohere/rerank-4-fast@50 | 490 | 1217 | 10% | 0.63 | 0.54 | 0.48 | 0.68 | 0.33 | 0.78 | 100% | 465 | 1182 | 0% | 0.00220 |
| vector+lexical+graph rerank=cohere/rerank-4-pro@50 | 526 | 1228 | 10% | 0.64 | 0.54 | 0.49 | 0.69 | 0.33 | 0.79 | 100% | 511 | 1192 | 0% | 0.00275 |
| vector+lexical+graph rerank=cohere/rerank-v3.5@50 | 530 | 857 | 10% | 0.63 | 0.53 | 0.49 | 0.68 | 0.32 | 0.78 | 100% | 507 | 793 | 0% | 0.00200 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 | 370 | 550 | 10% | 0.64 | 0.55 | 0.49 | 0.69 | 0.32 | 0.78 | 100% | 338 | 459 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 | 376 | 583 | 10% | 0.64 | 0.54 | 0.49 | 0.69 | 0.33 | 0.78 | 100% | 347 | 483 | 0% | 0.00030 |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 | 356 | 524 | 10% | 0.64 | 0.54 | 0.49 | 0.69 | 0.32 | 0.78 | 100% | 327 | 439 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 | 373 | 580 | 10% | 0.64 | 0.54 | 0.49 | 0.69 | 0.32 | 0.78 | 100% | 341 | 510 | 0% | 0.00030 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 | 465 | 889 | 10% | 0.61 | 0.52 | 0.47 | 0.66 | 0.32 | 0.77 | 100% | 433 | 835 | 0% | 0.00168 |
| vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 | 527 | 927 | 10% | 0.63 | 0.54 | 0.48 | 0.69 | 0.32 | 0.78 | 100% | 512 | 1020 | 0% | 0.00168 |
| vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 | 492 | 949 | 10% | 0.66 | 0.56 | 0.50 | 0.70 | 0.33 | 0.79 | 100% | 484 | 895 | 0% | 0.00000 |

# Wins and losses against all three backends

## role_semantic

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Anu Jain · Founder & Principal Designer @ Atelier Oleana; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Nitya Noronha · Head of Design @ Stealth Startup  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce
- **losse** -0.10: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✓ Carrie Parks · Software Digital Platforms US Security Technical Sales Director @ Microsoft  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=cohere/rerank-5-pro@50 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce
- **losse** -0.10: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✓ Carrie Parks · Software Digital Platforms US Security Technical Sales Director @ Microsoft; ✗ Holly Roland · Advisory Partner @ Cota Capital  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=cohere/rerank-4-fast@50 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "engineering leadership at Uber"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✓ Himaanshu Gupta · Director, Engineering - AI @ Uber; ✓ Achal Shah · Engineering Leader @ Uber; ✓ Sowjanya Puligadda · Senior Engineering Manager @ Uber  
  all three: ✓ Himaanshu Gupta · Director, Engineering - AI @ Uber; ✓ Achal Shah · Engineering Leader @ Uber; ✗ Deepak Bobbarjung · Principal Engineer @ Uber
- **losse** -0.10: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✗ Isis Guerrero · Distributor Account Coordinator @ Allbirds; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong
- **losse** -0.10: "ex-Uber data and analytics people"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✗ Brady Watkinson · Senior Software Engineer @ Zip; ✗ DBA Farhin Chowdhury · Research Methodology Consultant @ Freelance; ✓ Yijun Z. · Founding Engineer @ Dealops  
  all three: ✗ Brady Watkinson · Senior Software Engineer @ Zip; ✓ Pablo Felgueres · Research Engineer @ Harvey; ✓ DPhil. Gabriel Durkin · Senior Manager @ Google

### vector+lexical+graph rerank=cohere/rerank-4-pro@50 (R@5)
- **win** +0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ Veronica Peña · Customer Success Manager @ Notion  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.09: "ex-Google product leaders"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✗ Darren Delaye · Principal Product Designer @ DoorDash  
  all three: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✗ Darren Delaye · Principal Product Designer @ DoorDash
- **losse** -0.09: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

### vector+lexical+graph rerank=cohere/rerank-v3.5@50 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Anu Jain · Founder & Principal Designer @ Atelier Oleana; ✗ Mo Derakhshanian · Marketing Consultant @ Dropbox  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.50: "go-to-market people at DoorDash"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✗ Danielle Gonzalez · Lead Program Manager, Recruiting Operations @ DoorDash; ✗ Nandita Rao Narla · Director, Privacy and Product Compliance @ DoorDash; ✗ Darren Delaye · Principal Product Designer @ DoorDash  
  all three: ✗ Nandita Rao Narla · Director, Privacy and Product Compliance @ DoorDash; ✓ Julia Braginsky · Senior Manager, New Verticals @ DoorDash; ✗ Angel Lee · Senior Product Manager @ DoorDash
- **losse** -0.20: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Cindy Cooley · Impact Coach @ TechWomen; ✗ Holly Roland · Advisory Partner @ Cota Capital  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 (R@5)
- **win** +0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Veronica Peña · Customer Success Manager @ Notion; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.09: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

### vector+lexical+graph rerank=mongodb/rerank-3@50 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.50: "go-to-market people at DoorDash"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✗ Danielle Gonzalez · Lead Program Manager, Recruiting Operations @ DoorDash; ✓ Julia Braginsky · Senior Manager, New Verticals @ DoorDash; ✗ Nandita Rao Narla · Director, Privacy and Product Compliance @ DoorDash  
  all three: ✗ Nandita Rao Narla · Director, Privacy and Product Compliance @ DoorDash; ✓ Julia Braginsky · Senior Manager, New Verticals @ DoorDash; ✗ Angel Lee · Senior Product Manager @ DoorDash
- **losse** -0.09: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 (R@5)
- **win** +0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ Mo Derakhshanian · Marketing Consultant @ Dropbox  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.10: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Isis Guerrero · Distributor Account Coordinator @ Allbirds; ✗ Holly Roland · Advisory Partner @ Cota Capital  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong
- **losse** -0.09: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce
- **losse** -0.09: "ex-Google product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✓ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide  
  all three: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✗ Darren Delaye · Principal Product Designer @ DoorDash

### vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Mo Derakhshanian · Marketing Consultant @ Dropbox  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.33: "ex-Apple design leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✗ Brad Puder · Lead Product Manager, AI @ Rad AI; ✗ David Temkin · Product Development Consultant @ Self-employed  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.30: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✗ Isis Guerrero · Distributor Account Coordinator @ Allbirds; ✗ Holly Roland · Advisory Partner @ Cota Capital; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Veronica Peña · Customer Success Manager @ Notion  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce
- **losse** -0.10: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✗ Holly Roland · Advisory Partner @ Cota Capital; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 (R@5)
- **win** +0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta
- **losse** -0.09: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Nitya Noronha · Head of Design @ Stealth Startup  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

## synthetic company/graph

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=cohere/rerank-5-pro@50 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Lyft · Ground Passenger Transportation  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=cohere/rerank-4-fast@50 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✓ DoorDash · Software Development; ✓ Databricks · Software Development; ✓ Airbnb · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✗ Salesforce · Software Development; ✗ Uber · Internet Marketplace Platforms; ✓ Lyft · Ground Passenger Transportation  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=cohere/rerank-4-pro@50 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✓ Docusign · Software Development; ✓ Okta · Software Development; ✓ Airbnb · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✗ Databricks · Software Development; ✗ Docusign · Software Development; ✓ Salesforce · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✗ Uber · Internet Marketplace Platforms; ✓ Lyft · Ground Passenger Transportation; ✗ Handshake · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=cohere/rerank-v3.5@50 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✓ Databricks · Software Development; ✓ DoorDash · Software Development; ✓ Autodesk · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✗ Uber · Internet Marketplace Platforms; ✓ Lyft · Ground Passenger Transportation; ✗ Scale AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.04: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✗ Unity · Software Development; ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✓ Okta · Software Development; ✓ Databricks · Software Development; ✓ DoorDash · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✗ Scale AI · Software Development; ✗ Handshake · Software Development; ✗ Salesforce · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3@50 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✓ Okta · Software Development; ✓ Airbnb · Software Development; ✓ Docusign · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✗ Handshake · Software Development; ✗ Scale AI · Software Development; ✗ Uber · Internet Marketplace Platforms  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✗ Docusign · Software Development; ✓ Salesforce · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✓ DoorDash · Software Development; ✓ Databricks · Software Development; ✓ Okta · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✗ Databricks · Software Development; ✓ Salesforce · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✗ Scale AI · Software Development; ✗ Handshake · Software Development; ✓ Lyft · Ground Passenger Transportation  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✓ Airbnb · Software Development; ✓ Autodesk · Software Development; ✓ Okta · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.33: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✗ Salesforce · Software Development; ✗ Uber · Internet Marketplace Platforms; ✗ Scale AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 (R@5)
- **win** +0.04: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✗ You.com · Software Development; ✓ Wells Fargo · Financial Services; ✓ Handshake · Software Development  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development
- **losse** -0.33: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✓ Salesforce · Software Development; ✗ Gusto · Software Development; ✗ Harvey · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✗ Doximity · Software Development; ✗ Handshake · Software Development; ✗ Salesforce · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 (R@5)
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✗ Armada · Software Development; ✓ Lyft · Ground Passenger Transportation; ✗ Handshake · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✓ Okta · Software Development; ✓ DoorDash · Software Development; ✓ Docusign · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✗ Uber · Internet Marketplace Platforms; ✗ Handshake · Software Development; ✗ Yelp · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

## synthetic person/graph

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✗ Jared Sires · GTM @ Anthropic; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✓ Kerry O'Brien · Partner @ MV Technology Partners  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=cohere/rerank-5-pro@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=cohere/rerank-5-pro@50: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=cohere/rerank-4-fast@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic; ✓ Kerry O'Brien · Partner @ MV Technology Partners  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=cohere/rerank-4-fast@50: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=cohere/rerank-4-pro@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=cohere/rerank-4-pro@50: ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=cohere/rerank-v3.5@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✓ Will Kletter · Chief Operating Officer @ ClimateAi; ✓ Brendan Plunkett · Product Lead @ Salient; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=cohere/rerank-v3.5@50: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic; ✗ Ben Miller · Staff Product Manager @ Shippo  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-3@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic; ✗ Ben Miller · Staff Product Manager @ Shippo  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-3@50: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic; ✓ Kerry O'Brien · Partner @ MV Technology Partners  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic; ✗ Ben Miller · Staff Product Manager @ Shippo  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✗ Jeevan Kalanithi · CEO @ OpenSpace  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.17: "people who work at Keker, Van Nest & Peters LLP"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-0.6b@50: ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP  
  all three: ✓ Cody Harris · Partner @ Keker, Van Nest & Peters LLP; ✓ Mark Gomes · Receptionist @ Keker, Van Nest & Peters LLP; ✓ Ian Kanig · Of Counsel @ Keker, Van Nest & Peters LLP

### vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic; ✓ Kerry O'Brien · Partner @ MV Technology Partners  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=qwen/qwen3-reranker-8b@50: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ 🤿 Ken Mayer · Technical Lead @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50 (R@5)
- **win** +1.00: "ex-Twitter people working at OpenAI"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✓ Pratik Tandel · Member of Technical Staff @ OpenAI; ✓ Tal Stramer · Member of Technical Staff @ OpenAI  
  all three: (nothing)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Kate Michel · Software Engineer @ Pinterest  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=nvidia/nemotron-3.5-rerank-8b:free@50: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki
