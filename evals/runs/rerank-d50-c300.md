# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 28 | 113 | 4% | 0.44 | 0.27 | 0.37 | 0.41 | 0.28 | 0.54 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 384 | 485 | 4% | 0.48 | 0.30 | 0.41 | 0.45 | 0.29 | 0.57 | 334 | 395 | 0% | 0.00007 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 376 | 544 | 4% | 0.49 | 0.31 | 0.42 | 0.45 | 0.30 | 0.57 | 332 | 418 | 0% | 0.00016 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 382 | 521 | 4% | 0.47 | 0.30 | 0.41 | 0.44 | 0.29 | 0.56 | 334 | 400 | 0% | 0.00007 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 403 | 629 | 4% | 0.50 | 0.31 | 0.41 | 0.44 | 0.30 | 0.57 | 361 | 533 | 0% | 0.00016 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 464 | 665 | 4% | 0.49 | 0.32 | 0.39 | 0.42 | 0.29 | 0.56 | 413 | 518 | 0% | 0.00007 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 20 | 99 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 350 | 539 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 305 | 399 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 337 | 542 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 298 | 416 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 341 | 578 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 298 | 397 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 371 | 553 | 1% | 0.70 | 0.64 | 0.52 | 0.80 | 0.34 | 0.87 | 330 | 448 | 0% | 0.00012 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 413 | 571 | 1% | 0.71 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 372 | 456 | 0% | 0.00005 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 39 | 162 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 334 | 471 | 0% | 0.75 | 0.43 | 0.63 | 0.65 | 0.45 | 0.80 | 237 | 313 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 341 | 421 | 0% | 0.72 | 0.41 | 0.62 | 0.65 | 0.45 | 0.81 | 264 | 317 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 347 | 561 | 0% | 0.73 | 0.43 | 0.64 | 0.66 | 0.44 | 0.80 | 256 | 295 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 378 | 556 | 0% | 0.72 | 0.41 | 0.62 | 0.66 | 0.45 | 0.80 | 272 | 386 | 0% | 0.00006 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 411 | 495 | 0% | 0.75 | 0.43 | 0.63 | 0.65 | 0.44 | 0.80 | 298 | 421 | 0% | 0.00003 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 12 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 16 | 23 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 17 | 21 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 20 | 32 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 17 | 23 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 28 | 66 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 345 | 390 | 0% | – | – | – | – | – | – | 292 | 320 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 324 | 430 | 0% | – | – | – | – | – | – | 288 | 389 | 0% | 0.00014 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 355 | 457 | 0% | – | – | – | – | – | – | 299 | 402 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 372 | 487 | 0% | – | – | – | – | – | – | 330 | 446 | 0% | 0.00014 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 418 | 569 | 0% | – | – | – | – | – | – | 368 | 456 | 0% | 0.00006 |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 3.90 | 15 | 5% | 0.69 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 292 | 425 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.31 | 0.88 | 277 | 399 | 0% | 0.00002 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 252 | 391 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.31 | 0.88 | 245 | 368 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 255 | 393 | 5% | 0.69 | 0.69 | 0.50 | 0.83 | 0.31 | 0.88 | 241 | 347 | 0% | 0.00002 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 270 | 399 | 5% | 0.69 | 0.69 | 0.50 | 0.83 | 0.31 | 0.88 | 258 | 368 | 0% | 0.00004 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 319 | 469 | 5% | 0.70 | 0.70 | 0.50 | 0.83 | 0.31 | 0.88 | 306 | 450 | 0% | 0.00002 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 27 | 136 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 382 | 536 | 0% | – | – | – | – | – | – | 326 | 412 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 387 | 536 | 0% | – | – | – | – | – | – | 336 | 432 | 0% | 0.00014 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 363 | 643 | 0% | – | – | – | – | – | – | 319 | 443 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 409 | 596 | 0% | – | – | – | – | – | – | 356 | 459 | 0% | 0.00014 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 436 | 583 | 0% | – | – | – | – | – | – | 391 | 463 | 0% | 0.00006 |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.00 | 6.88 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 6.35 | 15 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 6.20 | 7.52 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 5.15 | 46 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 3.95 | 11 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 8.15 | 20 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 65 | 106 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 482 | 1133 | 0% | – | – | – | – | – | – | 354 | 960 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 457 | 643 | 0% | – | – | – | – | – | – | 347 | 419 | 0% | 0.00019 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 462 | 604 | 0% | – | – | – | – | – | – | 328 | 378 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 486 | 646 | 0% | – | – | – | – | – | – | 377 | 417 | 0% | 0.00019 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 507 | 581 | 0% | – | – | – | – | – | – | 406 | 434 | 0% | 0.00008 |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 18 | 100 | 10% | 0.62 | 0.52 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 | 344 | 524 | 10% | 0.63 | 0.53 | 0.49 | 0.68 | 0.32 | 0.77 | 100% | 310 | 399 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 | 337 | 537 | 10% | 0.63 | 0.53 | 0.49 | 0.68 | 0.32 | 0.77 | 100% | 308 | 418 | 0% | 0.00012 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 | 337 | 563 | 10% | 0.62 | 0.53 | 0.49 | 0.68 | 0.32 | 0.77 | 100% | 302 | 399 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-3@50 c300 | 363 | 561 | 10% | 0.63 | 0.53 | 0.49 | 0.68 | 0.32 | 0.77 | 100% | 335 | 454 | 0% | 0.00012 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 | 409 | 576 | 10% | 0.64 | 0.54 | 0.48 | 0.67 | 0.32 | 0.76 | 100% | 379 | 462 | 0% | 0.00005 |

# Wins and losses against all three backends

## role_semantic

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✗ Emily Poague · Owner, IV Nutrition @ IV Nutrition  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.20: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Isis Guerrero · Distributor Account Coordinator @ Allbirds; ✗ Alexandre de Boni · Director of Digital Marketing @ JLL Technologies  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✗ Emily Poague · Owner, IV Nutrition @ IV Nutrition  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Bhushan Suryavanshi · Founder & CEO @ MarketCrunch AI; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-3@50 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✗ Emily Poague · Owner, IV Nutrition @ IV Nutrition  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Nitya Noronha · Head of Design @ Stealth Startup  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

## synthetic company/graph

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ Databricks · Software Development; ✓ DoorDash · Software Development; ✓ Okta · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✗ Databricks · Software Development; ✓ Salesforce · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ Airbnb · Software Development; ✓ DoorDash · Software Development; ✓ Okta · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✗ Handshake · Software Development; ✗ Salesforce · Software Development; ✗ Scale AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✓ Okta · Software Development; ✓ Databricks · Software Development; ✓ Docusign · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✗ Handshake · Software Development; ✗ Scale AI · Software Development; ✗ Salesforce · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-3@50 c300 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ Okta · Software Development; ✓ Airbnb · Software Development; ✓ Docusign · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✗ Handshake · Software Development; ✗ Scale AI · Software Development; ✗ Uber · Internet Marketplace Platforms  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 (R@5)
- **win** +0.04: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✓ Handshake · Software Development; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

## synthetic person/graph

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Will Kletter · Chief Operating Officer @ ClimateAi; ✓ Brendan Plunkett · Product Lead @ Salient  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "people who used to work at Chime"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@50 c300: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Laura Guilbert · Head of Data Science & Analytics @ Mainstay  
  all three: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Kevin M. L. · Principal Product Marketing Manager @ SoFi

### vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Will Kletter · Chief Operating Officer @ ClimateAi; ✓ Brendan Plunkett · Product Lead @ Salient  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "people who used to work at Chime"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@50 c300: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Erin Rose Opperman · Vice President, Brand & Creative @ Upstart  
  all three: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Kevin M. L. · Principal Product Marketing Manager @ SoFi

### vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Brendan Plunkett · Product Lead @ Salient; ✓ Will Kletter · Chief Operating Officer @ ClimateAi  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "people who used to work at Chime"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@50 c300: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Erin Rose Opperman · Vice President, Brand & Creative @ Upstart  
  all three: ✓ Arthur Tonelli · Founder @ Stealth Startup; ✓ TianShi Ning · Senior Data Scientist @ Instacart; ✓ Kevin M. L. · Principal Product Marketing Manager @ SoFi

### vector+lexical+graph rerank=mongodb/rerank-3@50 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Alexandra Harbour · Director, Climate Investments @ Private Family Office  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Brendan Plunkett · Product Lead @ Salient; ✓ Will Kletter · Chief Operating Officer @ ClimateAi  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.33: "Sleeper employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ Yash Patel · Founder & Managing Partner @ Capra Ventures; ✓ Richie Mathews · Chief Revenue Officer & Board Member @ Joy; ✗ Benny Situ · Employee @ Adobe  
  all three: ✓ Jason Lin · Co-Founder & General Partner @ Lifelike Capital; ✓ Yash Patel · Founder & Managing Partner @ Capra Ventures; ✓ Richie Mathews · Chief Revenue Officer & Board Member @ Joy
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3@50 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300 (R@5)
- **win** +0.33: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Dmitriy Lyan · Founding Partner @ Aliveness Ventures; ✓ Raffi Krikorian · Chief Technology Officer @ Mozilla  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.11: "people who used to work at Boston Consulting Group (BCG)"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✓ Brendan Plunkett · Product Lead @ Salient; ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✓ Will Kletter · Chief Operating Officer @ ClimateAi  
  all three: ✓ Andrew Smolenski · Vice President, Monetization & Commercial Operations @ ŌURA; ✗ Ted Sanders · Member of the technical staff @ OpenAI; ✗ Varun Rao · Director of Product Management, Agents and AI Platform @ Fieldguide
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@50 c300: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
