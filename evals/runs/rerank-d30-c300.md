# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 26 | 125 | 4% | 0.44 | 0.27 | 0.37 | 0.41 | 0.28 | 0.54 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 323 | 706 | 4% | 0.48 | 0.30 | 0.41 | 0.45 | 0.29 | 0.56 | 278 | 438 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 352 | 467 | 4% | 0.50 | 0.32 | 0.42 | 0.45 | 0.30 | 0.56 | 303 | 354 | 0% | 0.00011 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 416 | 1050 | 4% | 0.47 | 0.31 | 0.41 | 0.44 | 0.29 | 0.56 | 321 | 475 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 334 | 525 | 4% | 0.49 | 0.31 | 0.41 | 0.44 | 0.29 | 0.57 | 287 | 413 | 0% | 0.00011 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 372 | 459 | 4% | 0.49 | 0.31 | 0.40 | 0.43 | 0.29 | 0.56 | 336 | 387 | 0% | 0.00005 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 19 | 100 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 312 | 547 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 266 | 423 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 333 | 550 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 286 | 375 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 312 | 473 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 268 | 346 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 322 | 525 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 274 | 361 | 0% | 0.00008 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 369 | 493 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 325 | 394 | 0% | 0.00003 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 38 | 158 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 318 | 549 | 0% | 0.73 | 0.42 | 0.62 | 0.64 | 0.44 | 0.79 | 227 | 440 | 0% | 0.00002 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 369 | 566 | 0% | 0.72 | 0.41 | 0.62 | 0.65 | 0.45 | 0.80 | 243 | 291 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 314 | 421 | 0% | 0.73 | 0.43 | 0.64 | 0.66 | 0.45 | 0.79 | 234 | 299 | 0% | 0.00002 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 374 | 891 | 0% | 0.72 | 0.41 | 0.62 | 0.66 | 0.44 | 0.79 | 272 | 342 | 0% | 0.00005 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 365 | 547 | 0% | 0.73 | 0.43 | 0.63 | 0.65 | 0.45 | 0.80 | 268 | 328 | 0% | 0.00002 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 12 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 20 | 39 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 17 | 23 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 11 | 23 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 13 | 15 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 25 | 43 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 316 | 624 | 0% | – | – | – | – | – | – | 264 | 519 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 338 | 425 | 0% | – | – | – | – | – | – | 291 | 378 | 0% | 0.00009 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 316 | 432 | 0% | – | – | – | – | – | – | 259 | 313 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 307 | 377 | 0% | – | – | – | – | – | – | 262 | 303 | 0% | 0.00009 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 374 | 444 | 0% | – | – | – | – | – | – | 323 | 393 | 0% | 0.00004 |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 3.80 | 17 | 5% | 0.69 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 253 | 399 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 244 | 396 | 0% | 0.00001 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 256 | 369 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 244 | 351 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 259 | 388 | 5% | 0.69 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 248 | 385 | 0% | 0.00001 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 254 | 416 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 242 | 373 | 0% | 0.00004 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 297 | 392 | 5% | 0.70 | 0.70 | 0.50 | 0.83 | 0.32 | 0.88 | 284 | 376 | 0% | 0.00002 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 31 | 120 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 330 | 553 | 0% | – | – | – | – | – | – | 280 | 383 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 341 | 613 | 0% | – | – | – | – | – | – | 295 | 440 | 0% | 0.00010 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 324 | 505 | 0% | – | – | – | – | – | – | 274 | 345 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 343 | 524 | 0% | – | – | – | – | – | – | 289 | 362 | 0% | 0.00010 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 390 | 543 | 0% | – | – | – | – | – | – | 336 | 394 | 0% | 0.00004 |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.15 | 13 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 11 | 94 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 4.10 | 11 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 5.70 | 17 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 4.05 | 7.95 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 4.80 | 16 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 68 | 120 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 368 | 471 | 0% | – | – | – | – | – | – | 280 | 323 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 428 | 624 | 0% | – | – | – | – | – | – | 312 | 341 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 395 | 484 | 0% | – | – | – | – | – | – | 298 | 348 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 392 | 563 | 0% | – | – | – | – | – | – | 288 | 327 | 0% | 0.00012 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 450 | 525 | 0% | – | – | – | – | – | – | 342 | 417 | 0% | 0.00005 |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 17 | 98 | 10% | 0.62 | 0.52 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 | 307 | 545 | 10% | 0.63 | 0.53 | 0.48 | 0.68 | 0.32 | 0.77 | 100% | 268 | 426 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 | 327 | 524 | 10% | 0.63 | 0.54 | 0.49 | 0.68 | 0.32 | 0.77 | 100% | 291 | 373 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 | 312 | 583 | 10% | 0.62 | 0.53 | 0.49 | 0.68 | 0.32 | 0.76 | 100% | 274 | 380 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-3@30 c300 | 317 | 524 | 10% | 0.63 | 0.54 | 0.48 | 0.68 | 0.32 | 0.77 | 100% | 277 | 363 | 0% | 0.00008 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 | 365 | 489 | 10% | 0.63 | 0.54 | 0.48 | 0.68 | 0.32 | 0.76 | 100% | 327 | 391 | 0% | 0.00004 |

# Wins and losses against all three backends

## role_semantic

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✗ Emily Poague · Owner, IV Nutrition @ IV Nutrition  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✗ Emily Poague · Owner, IV Nutrition @ IV Nutrition  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Bhushan Suryavanshi · Founder & CEO @ MarketCrunch AI; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-3@30 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Nitya Noronha · Head of Design @ Stealth Startup  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

## synthetic company/graph

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✓ Databricks · Software Development; ✓ Okta · Software Development; ✓ DoorDash · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✗ Databricks · Software Development; ✓ Salesforce · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✗ Handshake · Software Development; ✗ Scale AI · Software Development; ✗ Uber · Internet Marketplace Platforms  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ Airbnb · Software Development; ✓ DoorDash · Software Development; ✓ Okta · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✗ Handshake · Software Development; ✗ Salesforce · Software Development; ✗ Scale AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✓ Okta · Software Development; ✓ Databricks · Software Development; ✓ Docusign · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✗ Handshake · Software Development; ✗ Scale AI · Software Development; ✗ Square · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-3@30 c300 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ Okta · Software Development; ✓ Airbnb · Software Development; ✓ DoorDash · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✗ Handshake · Software Development; ✗ Scale AI · Software Development; ✗ Uber · Internet Marketplace Platforms  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

## synthetic person/graph

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Will Kletter · Chief Operating Officer @ ClimateAi; ✓ Brendan Plunkett · Product Lead @ Salient  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "people who used to work at Chime"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@30 c300: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Laura Guilbert · Head of Data Science & Analytics @ Mainstay  
  all three: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Kevin M. L. · Principal Product Marketing Manager @ SoFi

### vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Will Kletter · Chief Operating Officer @ ClimateAi; ✓ Brendan Plunkett · Product Lead @ Salient  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "people who used to work at Chime"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@30 c300: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Erin Rose Opperman · Vice President, Brand & Creative @ Upstart  
  all three: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Kevin M. L. · Principal Product Marketing Manager @ SoFi

### vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Brendan Plunkett · Product Lead @ Salient; ✓ Will Kletter · Chief Operating Officer @ ClimateAi  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "people who used to work at Chime"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@30 c300: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Erin Rose Opperman · Vice President, Brand & Creative @ Upstart  
  all three: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Kevin M. L. · Principal Product Marketing Manager @ SoFi

### vector+lexical+graph rerank=mongodb/rerank-3@30 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Brendan Plunkett · Product Lead @ Salient; ✓ Will Kletter · Chief Operating Officer @ ClimateAi  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "people who used to work at Chime"  
  vector+lexical+graph rerank=mongodb/rerank-3@30 c300: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Erin Rose Opperman · Vice President, Brand & Creative @ Upstart  
  all three: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Kevin M. L. · Principal Product Marketing Manager @ SoFi

### vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Raffi Krikorian · Chief Technology Officer @ Mozilla  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300: ✓ Brendan Plunkett · Product Lead @ Salient; ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Will Kletter · Chief Operating Officer @ ClimateAi  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@30 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
