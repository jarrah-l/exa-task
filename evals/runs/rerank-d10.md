# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 434 | 711 | 7% | 0.43 | 0.26 | 0.36 | 0.39 | 0.27 | 0.51 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 305 | 483 | 4% | 0.47 | 0.29 | 0.37 | 0.41 | 0.28 | 0.54 | 265 | 309 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 312 | 603 | 4% | 0.48 | 0.31 | 0.37 | 0.41 | 0.28 | 0.54 | 269 | 318 | 0% | 0.00011 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 292 | 548 | 4% | 0.48 | 0.30 | 0.37 | 0.41 | 0.28 | 0.54 | 250 | 294 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 309 | 500 | 4% | 0.49 | 0.31 | 0.37 | 0.41 | 0.28 | 0.54 | 270 | 295 | 0% | 0.00011 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 358 | 760 | 4% | 0.47 | 0.30 | 0.37 | 0.41 | 0.28 | 0.54 | 317 | 662 | 0% | 0.00004 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 407 | 684 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 298 | 458 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 258 | 373 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 318 | 543 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 267 | 413 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 300 | 684 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 251 | 405 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 310 | 491 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 265 | 330 | 0% | 0.00008 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 346 | 487 | 1% | 0.70 | 0.65 | 0.52 | 0.80 | 0.34 | 0.87 | 304 | 374 | 0% | 0.00003 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 385 | 592 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 308 | 423 | 0% | 0.73 | 0.42 | 0.64 | 0.65 | 0.45 | 0.80 | 225 | 285 | 0% | 0.00002 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 340 | 561 | 0% | 0.72 | 0.41 | 0.64 | 0.65 | 0.45 | 0.80 | 252 | 351 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 362 | 777 | 0% | 0.73 | 0.42 | 0.64 | 0.65 | 0.45 | 0.80 | 236 | 619 | 0% | 0.00002 |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 345 | 439 | 0% | 0.73 | 0.42 | 0.64 | 0.65 | 0.45 | 0.80 | 259 | 300 | 0% | 0.00006 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 380 | 573 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | 298 | 386 | 0% | 0.00002 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 390 | 677 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 20 | 25 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 15 | 15 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 28 | 91 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 18 | 21 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 20 | 49 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 431 | 591 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 289 | 380 | 0% | – | – | – | – | – | – | 240 | 318 | 0% | 0.00002 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 312 | 512 | 0% | – | – | – | – | – | – | 240 | 388 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 272 | 542 | 0% | – | – | – | – | – | – | 225 | 278 | 0% | 0.00002 |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 290 | 339 | 0% | – | – | – | – | – | – | 246 | 291 | 0% | 0.00006 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 338 | 472 | 0% | – | – | – | – | – | – | 293 | 368 | 0% | 0.00002 |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 336 | 662 | 4% | 0.70 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 265 | 359 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 252 | 351 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 270 | 327 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 258 | 310 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 255 | 366 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 241 | 298 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 258 | 310 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 246 | 294 | 0% | 0.00006 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 315 | 422 | 5% | 0.70 | 0.69 | 0.50 | 0.83 | 0.32 | 0.88 | 303 | 379 | 0% | 0.00003 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 426 | 713 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 314 | 459 | 0% | – | – | – | – | – | – | 262 | 363 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 342 | 585 | 0% | – | – | – | – | – | – | 282 | 435 | 0% | 0.00010 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 345 | 746 | 0% | – | – | – | – | – | – | 265 | 374 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 341 | 533 | 0% | – | – | – | – | – | – | 281 | 356 | 0% | 0.00010 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 358 | 477 | 0% | – | – | – | – | – | – | 307 | 356 | 0% | 0.00004 |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 390 | 726 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 9.20 | 18 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 5.20 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 5.35 | 8.31 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 7.25 | 17 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 4.90 | 18 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 444 | 654 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 375 | 590 | 0% | – | – | – | – | – | – | 268 | 491 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 379 | 478 | 0% | – | – | – | – | – | – | 274 | 307 | 0% | 0.00010 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 413 | 585 | 0% | – | – | – | – | – | – | 267 | 456 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 366 | 421 | 0% | – | – | – | – | – | – | 268 | 336 | 0% | 0.00010 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 400 | 479 | 0% | – | – | – | – | – | – | 304 | 368 | 0% | 0.00004 |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 411 | 701 | 10% | 0.62 | 0.53 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | – | – | – | – |
| vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 | 294 | 457 | 10% | 0.62 | 0.53 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | 259 | 366 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@10 | 311 | 529 | 10% | 0.63 | 0.53 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | 268 | 410 | 0% | 0.00009 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@10 | 289 | 634 | 10% | 0.63 | 0.53 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | 251 | 380 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-3@10 | 305 | 484 | 10% | 0.63 | 0.54 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | 267 | 324 | 0% | 0.00009 |
| vector+lexical+graph rerank=cohere/rerank-5-fast@10 | 343 | 505 | 10% | 0.63 | 0.54 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | 306 | 408 | 0% | 0.00004 |

# Wins and losses against all three backends

## role_semantic

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "design leaders at Autodesk"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✓ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk; ✗ Anifer Pita · Senior Creative Strategist @ Autodesk; ✗ Sagar Baraskar · Senior Experience Design Researcher @ Autodesk  
  all three: (nothing)
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-2.5@10 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Bhushan Suryavanshi · Founder & CEO @ MarketCrunch AI; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-3-lite@10 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.50: "go-to-market people at DoorDash"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✗ Nash Lomeli · Data Scientist @ DoorDash; ✓ Julia Braginsky · Senior Manager, New Verticals @ DoorDash; ✓ Caitlin Kang · Associate Manager, Strategy & Operations @ DoorDash  
  all three: ✗ Nash Lomeli · Data Scientist @ DoorDash; ✗ Sherry Xia · Senior Manager Data Science @ DoorDash; ✗ Colin Lohner · Sr. Design Technologist (Design Systems Engineer) @ DoorDash
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Bhushan Suryavanshi · Founder & CEO @ MarketCrunch AI  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=mongodb/rerank-3@10 (R@5)
- **win** +0.50: "engineering leadership at Meta"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✓ Hao Huang · Engineering Lead @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta  
  all three: ✓ Hao Huang · Engineering Lead @ Meta; ✗ Joona Rahko · Staff Engineer @ Meta; ✓ Yogesh Upadhyay · Engineering Manager - AI Infra @ Meta
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Bhushan Suryavanshi · Founder & CEO @ MarketCrunch AI; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

### vector+lexical+graph rerank=cohere/rerank-5-fast@10 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@10: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.50: "go-to-market people at DoorDash"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@10: ✗ Nash Lomeli · Data Scientist @ DoorDash; ✓ Julia Braginsky · Senior Manager, New Verticals @ DoorDash; ✗ Saumaan Vahabi · Senior Recruiter @ DoorDash  
  all three: ✗ Nash Lomeli · Data Scientist @ DoorDash; ✗ Sherry Xia · Senior Manager Data Science @ DoorDash; ✗ Colin Lohner · Sr. Design Technologist (Design Systems Engineer) @ DoorDash
- **losse** -0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@10: ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✗ Paul Cichocki · Product & Commercial Strategy Lead @ Artificial Advantage  
  all three: ✓ Steve Benson · Founder and CEO @ Badger Maps, Inc.; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@10: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord

## synthetic company/graph

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✓ DoorDash · Software Development; ✓ Databricks · Software Development; ✓ Airbnb · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✗ Databricks · Software Development; ✓ Salesforce · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✗ Handshake · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-2.5@10 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✓ Airbnb · Software Development; ✓ DoorDash · Software Development; ✓ Autodesk · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.33: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✗ Handshake · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-3-lite@10 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✓ Databricks · Software Development; ✓ DoorDash · Software Development; ✓ Okta · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✗ Salesforce · Software Development; ✗ Uber · Internet Marketplace Platforms; ✗ Scale AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-3@10 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✓ Airbnb · Software Development; ✓ DoorDash · Software Development; ✓ Okta · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✗ Docusign · Software Development; ✓ Salesforce · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✗ Uber · Internet Marketplace Platforms; ✗ Handshake · Software Development; ✗ Salesforce · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

## synthetic person/graph

### vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Manal Habib · CEO and Founder @ MightyFly; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth; ✗ Jeevan Kalanithi · CEO @ OpenSpace
- **win** +0.03: "ex-PwC alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✓ Sachin Chopra · Staff Product Manager @ Checkr, Inc.; ✓ Khurshid Ahmad · Assistant Controller @ ATEL Capital Group  
  all three: ✓ Sachin Chopra · Staff Product Manager @ Checkr, Inc.; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Shuyang Du · Member of Technical Staff @ OpenAI
- **losse** -1.00: "ex-RuffaloCODY alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: (nothing)  
  all three: ✓ Byrd Bannick (he/him) · Freelance Bookkeeping & Small Business Consulting @ Various Small Businesses; ✓ Gillian Barrett · HR Business Partner @ Baker Botts; ✓ Alexandra Schilling · Director, People & Culture @ TATCHA
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5-lite@10: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=mongodb/rerank-2.5@10 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Manal Habib · CEO and Founder @ MightyFly; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth; ✗ Jeevan Kalanithi · CEO @ OpenSpace
- **win** +0.14: "people who used to work at New Relic, Inc."  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✓ Gerard James Roy · Enterprise GTM @ Vapi; ✓ Kasia Rzepnikowska · Managing Partner @ KB&A Accounting; ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty  
  all three: ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Terri Lomax · Senior Customer Success Manager @ Zendesk
- **losse** -1.00: "ex-RuffaloCODY alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: (nothing)  
  all three: ✓ Byrd Bannick (he/him) · Freelance Bookkeeping & Small Business Consulting @ Various Small Businesses; ✓ Gillian Barrett · HR Business Partner @ Baker Botts; ✓ Alexandra Schilling · Director, People & Culture @ TATCHA
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@10: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=mongodb/rerank-3-lite@10 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Manal Habib · CEO and Founder @ MightyFly; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth; ✗ Jeevan Kalanithi · CEO @ OpenSpace
- **win** +0.03: "ex-PwC alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✓ Sachin Chopra · Staff Product Manager @ Checkr, Inc.; ✓ Laura Guilbert · Head of Data Science & Analytics @ Mainstay; ✗ Alex Southworth · Advisor @ Jetson  
  all three: ✓ Sachin Chopra · Staff Product Manager @ Checkr, Inc.; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Shuyang Du · Member of Technical Staff @ OpenAI
- **losse** -1.00: "ex-RuffaloCODY alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: (nothing)  
  all three: ✓ Byrd Bannick (he/him) · Freelance Bookkeeping & Small Business Consulting @ Various Small Businesses; ✓ Gillian Barrett · HR Business Partner @ Baker Botts; ✓ Alexandra Schilling · Director, People & Culture @ TATCHA
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@10: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=mongodb/rerank-3@10 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Manal Habib · CEO and Founder @ MightyFly; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth; ✗ Jeevan Kalanithi · CEO @ OpenSpace
- **win** +0.14: "people who used to work at New Relic, Inc."  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✓ Gerard James Roy · Enterprise GTM @ Vapi; ✓ Kasia Rzepnikowska · Managing Partner @ KB&A Accounting; ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty  
  all three: ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Terri Lomax · Senior Customer Success Manager @ Zendesk
- **losse** -1.00: "ex-RuffaloCODY alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: (nothing)  
  all three: ✓ Byrd Bannick (he/him) · Freelance Bookkeeping & Small Business Consulting @ Various Small Businesses; ✓ Gillian Barrett · HR Business Partner @ Baker Botts; ✓ Alexandra Schilling · Director, People & Culture @ TATCHA
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3@10: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow

### vector+lexical+graph rerank=cohere/rerank-5-fast@10 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@10: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Manal Habib · CEO and Founder @ MightyFly; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth; ✗ Jeevan Kalanithi · CEO @ OpenSpace
- **win** +0.14: "people who used to work at New Relic, Inc."  
  vector+lexical+graph rerank=cohere/rerank-5-fast@10: ✓ Gerard James Roy · Enterprise GTM @ Vapi; ✓ Kasia Rzepnikowska · Managing Partner @ KB&A Accounting; ✓ Jen Shumann Chang · VP of Partnerships @ Vercel  
  all three: ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Terri Lomax · Senior Customer Success Manager @ Zendesk
- **losse** -1.00: "ex-RuffaloCODY alumni"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@10: (nothing)  
  all three: ✓ Byrd Bannick (he/him) · Freelance Bookkeeping & Small Business Consulting @ Various Small Businesses; ✓ Gillian Barrett · HR Business Partner @ Baker Botts; ✓ Alexandra Schilling · Director, People & Culture @ TATCHA
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@10: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
