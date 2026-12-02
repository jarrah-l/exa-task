# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 29 | 120 | 4% | 0.44 | 0.27 | 0.37 | 0.41 | 0.28 | 0.54 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 353 | 522 | 4% | 0.50 | 0.30 | 0.42 | 0.45 | 0.29 | 0.56 | 312 | 379 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 378 | 506 | 4% | 0.51 | 0.32 | 0.42 | 0.46 | 0.30 | 0.57 | 330 | 383 | 0% | 0.00029 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 430 | 1173 | 4% | 0.51 | 0.33 | 0.41 | 0.45 | 0.30 | 0.57 | 354 | 522 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 378 | 529 | 4% | 0.50 | 0.32 | 0.42 | 0.44 | 0.29 | 0.56 | 339 | 437 | 0% | 0.00029 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 472 | 671 | 4% | 0.50 | 0.31 | 0.41 | 0.45 | 0.29 | 0.57 | 433 | 583 | 0% | 0.00012 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 22 | 120 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 343 | 753 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 300 | 491 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 351 | 532 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 306 | 402 | 0% | 0.00019 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 340 | 484 | 1% | 0.70 | 0.65 | 0.53 | 0.80 | 0.34 | 0.87 | 296 | 368 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 403 | 970 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 337 | 539 | 0% | 0.00019 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 421 | 610 | 1% | 0.71 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 379 | 473 | 0% | 0.00008 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 44 | 173 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 335 | 505 | 0% | 0.73 | 0.42 | 0.63 | 0.66 | 0.45 | 0.80 | 249 | 353 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 373 | 538 | 0% | 0.71 | 0.40 | 0.63 | 0.65 | 0.45 | 0.81 | 296 | 335 | 0% | 0.00010 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 328 | 466 | 0% | 0.72 | 0.41 | 0.65 | 0.67 | 0.45 | 0.79 | 252 | 322 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 464 | 1773 | 0% | 0.71 | 0.41 | 0.63 | 0.66 | 0.45 | 0.80 | 318 | 444 | 0% | 0.00010 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 387 | 507 | 0% | 0.73 | 0.43 | 0.62 | 0.65 | 0.45 | 0.80 | 304 | 348 | 0% | 0.00004 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 12 | 13 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 14 | 15 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 16 | 18 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 39 | 50 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 15 | 19 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 11 | 14 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 30 | 78 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 343 | 576 | 0% | – | – | – | – | – | – | 292 | 352 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 343 | 448 | 0% | – | – | – | – | – | – | 298 | 371 | 0% | 0.00016 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 327 | 411 | 0% | – | – | – | – | – | – | 281 | 340 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 381 | 747 | 0% | – | – | – | – | – | – | 314 | 539 | 0% | 0.00016 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 409 | 486 | 0% | – | – | – | – | – | – | 362 | 436 | 0% | 0.00007 |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.40 | 19 | 5% | 0.69 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 260 | 403 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.89 | 248 | 393 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 276 | 399 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.89 | 269 | 374 | 0% | 0.00010 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 277 | 380 | 5% | 0.69 | 0.69 | 0.50 | 0.83 | 0.32 | 0.89 | 261 | 339 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 282 | 479 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.89 | 265 | 389 | 0% | 0.00010 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 332 | 647 | 5% | 0.70 | 0.70 | 0.50 | 0.83 | 0.32 | 0.89 | 318 | 623 | 0% | 0.00004 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 30 | 128 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 369 | 707 | 0% | – | – | – | – | – | – | 315 | 444 | 0% | 0.00010 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 369 | 530 | 0% | – | – | – | – | – | – | 319 | 437 | 0% | 0.00026 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 363 | 507 | 0% | – | – | – | – | – | – | 317 | 369 | 0% | 0.00010 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 473 | 996 | 0% | – | – | – | – | – | – | 375 | 540 | 0% | 0.00026 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 459 | 616 | 0% | – | – | – | – | – | – | 408 | 474 | 0% | 0.00011 |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.80 | 8.01 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 5.00 | 9.52 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 5.80 | 16 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 19 | 42 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 6.35 | 25 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 4.25 | 7.04 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 84 | 127 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 560 | 1513 | 0% | – | – | – | – | – | – | 351 | 537 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 423 | 603 | 0% | – | – | – | – | – | – | 337 | 373 | 0% | 0.00031 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 427 | 527 | 0% | – | – | – | – | – | – | 318 | 428 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 582 | 1130 | 0% | – | – | – | – | – | – | 381 | 897 | 0% | 0.00031 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 504 | 578 | 0% | – | – | – | – | – | – | 413 | 445 | 0% | 0.00013 |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 19 | 119 | 10% | 0.62 | 0.52 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 | 339 | 705 | 10% | 0.63 | 0.53 | 0.49 | 0.68 | 0.32 | 0.77 | 100% | 302 | 474 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 | 347 | 528 | 10% | 0.63 | 0.54 | 0.49 | 0.69 | 0.32 | 0.77 | 100% | 310 | 402 | 0% | 0.00021 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 | 341 | 531 | 10% | 0.64 | 0.54 | 0.49 | 0.69 | 0.32 | 0.77 | 100% | 304 | 405 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 | 387 | 920 | 10% | 0.63 | 0.54 | 0.49 | 0.68 | 0.32 | 0.77 | 100% | 337 | 533 | 0% | 0.00021 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 | 419 | 611 | 10% | 0.64 | 0.54 | 0.48 | 0.68 | 0.32 | 0.77 | 100% | 390 | 490 | 0% | 0.00009 |

# Wins and losses against all three backends

## role_semantic

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.25: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-2.5@30 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Bhushan Suryavanshi · Founder & CEO @ MarketCrunch AI; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-3-lite@30 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.50: "go-to-market people at DoorDash"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✓ Julia Braginsky · Senior Manager, New Verticals @ DoorDash; ✗ Nash Lomeli · Data Scientist @ DoorDash; ✓ Caitlin Kang · Associate Manager, Strategy & Operations @ DoorDash  
  all three: ✗ Nash Lomeli · Data Scientist @ DoorDash; ✗ Sherry Xia · Senior Manager Data Science @ DoorDash; ✗ Colin Lohner · Sr. Design Technologist (Design Systems Engineer) @ DoorDash
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Bhushan Suryavanshi · Founder & CEO @ MarketCrunch AI  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-3@30 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Bhushan Suryavanshi · Founder & CEO @ MarketCrunch AI; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=cohere/rerank-5-fast@30 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.50: "go-to-market people at DoorDash"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30: ✓ Julia Braginsky · Senior Manager, New Verticals @ DoorDash; ✗ Nash Lomeli · Data Scientist @ DoorDash; ✗ Saumaan Vahabi · Senior Recruiter @ DoorDash  
  all three: ✗ Nash Lomeli · Data Scientist @ DoorDash; ✗ Sherry Xia · Senior Manager Data Science @ DoorDash; ✗ Colin Lohner · Sr. Design Technologist (Design Systems Engineer) @ DoorDash
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

## synthetic company/graph

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✓ DoorDash · Software Development; ✓ Databricks · Software Development; ✓ Okta · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✗ Databricks · Software Development; ✓ Salesforce · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✗ Scale AI · Software Development; ✗ Handshake · Software Development; ✓ Lyft · Ground Passenger Transportation  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-2.5@30 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✓ Airbnb · Software Development; ✓ Autodesk · Software Development; ✓ DoorDash · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.33: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✗ Salesforce · Software Development; ✗ Uber · Internet Marketplace Platforms; ✗ Scale AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-3-lite@30 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✓ Okta · Software Development; ✓ Databricks · Software Development; ✓ DoorDash · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✗ Scale AI · Software Development; ✗ Handshake · Software Development; ✗ Salesforce · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3@30 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✓ Okta · Software Development; ✓ Airbnb · Software Development; ✓ Docusign · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✗ Handshake · Software Development; ✗ Scale AI · Software Development; ✗ Uber · Internet Marketplace Platforms  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✗ Docusign · Software Development; ✓ Salesforce · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=cohere/rerank-5-fast@30 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

## synthetic person/graph

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.03: "ex-PwC alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✓ Laura Guilbert · Head of Data Science & Analytics @ Mainstay; ✓ Reema Mitra · Board Member @ Bring Change to Mind (BC2M); ✗ Alex Southworth · Advisor @ Jetson  
  all three: ✓ Sachin Chopra · Staff Product Manager @ Checkr, Inc.; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Shuyang Du · Member of Technical Staff @ OpenAI
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=mongodb/rerank-2.5@30 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.14: "people who used to work at New Relic, Inc."  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✓ Gerard James Roy · Enterprise GTM @ Vapi; ✓ Kasia Rzepnikowska · Managing Partner @ KB&A Accounting; ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty  
  all three: ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Terri Lomax · Senior Customer Success Manager @ Zendesk
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=mongodb/rerank-3-lite@30 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=mongodb/rerank-3@30 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.14: "people who used to work at New Relic, Inc."  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✓ Gerard James Roy · Enterprise GTM @ Vapi; ✓ Kasia Rzepnikowska · Managing Partner @ KB&A Accounting; ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty  
  all three: ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Terri Lomax · Senior Customer Success Manager @ Zendesk
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3@30: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=cohere/rerank-5-fast@30 (R@5)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30: ✗ Jared Sires · GTM @ Anthropic; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✓ Kerry O'Brien · Partner @ MV Technology Partners  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
