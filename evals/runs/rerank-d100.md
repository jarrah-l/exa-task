# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 35 | 165 | 2% | 0.41 | 0.25 | 0.36 | 0.39 | 0.28 | 0.52 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 518 | 754 | 2% | 0.50 | 0.30 | 0.41 | 0.44 | 0.30 | 0.61 | 478 | 601 | 0% | 0.00028 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 454 | 706 | 2% | 0.51 | 0.32 | 0.41 | 0.45 | 0.30 | 0.57 | 422 | 574 | 0% | 0.00026 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 458 | 719 | 2% | 0.51 | 0.30 | 0.41 | 0.46 | 0.30 | 0.57 | 422 | 556 | 0% | 0.00066 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 21 | 119 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 471 | 753 | 1% | 0.72 | 0.67 | 0.53 | 0.82 | 0.34 | 0.88 | 437 | 666 | 0% | 0.00019 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 368 | 691 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | 330 | 545 | 0% | 0.00018 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 381 | 732 | 1% | 0.71 | 0.66 | 0.53 | 0.82 | 0.34 | 0.88 | 344 | 594 | 0% | 0.00045 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 42 | 181 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 461 | 983 | 0% | 0.75 | 0.43 | 0.63 | 0.65 | 0.45 | 0.79 | 375 | 919 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 322 | 461 | 0% | 0.72 | 0.41 | 0.64 | 0.66 | 0.45 | 0.79 | 246 | 343 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 334 | 473 | 0% | 0.71 | 0.40 | 0.63 | 0.65 | 0.45 | 0.80 | 262 | 371 | 0% | 0.00014 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 13 | 33 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 13 | 14 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 13 | 14 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 14 | 18 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 28 | 76 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 472 | 632 | 0% | – | – | – | – | – | – | 436 | 530 | 0% | 0.00017 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 427 | 555 | 0% | – | – | – | – | – | – | 373 | 488 | 0% | 0.00017 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 412 | 502 | 0% | – | – | – | – | – | – | 364 | 436 | 0% | 0.00041 |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.30 | 18 | 4% | 0.70 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 315 | 699 | 4% | 0.71 | 0.72 | 0.51 | 0.85 | 0.32 | 0.90 | 309 | 678 | 0% | 0.00005 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 273 | 440 | 4% | 0.70 | 0.71 | 0.51 | 0.84 | 0.32 | 0.90 | 262 | 423 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 273 | 413 | 4% | 0.71 | 0.71 | 0.51 | 0.85 | 0.32 | 0.90 | 265 | 383 | 0% | 0.00011 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 31 | 157 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 530 | 764 | 0% | – | – | – | – | – | – | 488 | 632 | 0% | 0.00025 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 444 | 668 | 0% | – | – | – | – | – | – | 394 | 538 | 0% | 0.00023 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 432 | 744 | 0% | – | – | – | – | – | – | 386 | 604 | 0% | 0.00058 |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.55 | 5.10 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 4.65 | 8.45 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 5.65 | 6.81 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 4.95 | 7.76 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 79 | 123 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 654 | 861 | 0% | – | – | – | – | – | – | 540 | 767 | 0% | 0.00044 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 645 | 878 | 0% | – | – | – | – | – | – | 528 | 716 | 0% | 0.00041 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 665 | 957 | 0% | – | – | – | – | – | – | 533 | 810 | 0% | 0.00103 |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 18 | 119 | 10% | 0.61 | 0.52 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@100 | 458 | 742 | 10% | 0.64 | 0.54 | 0.49 | 0.69 | 0.33 | 0.79 | 100% | 452 | 659 | 0% | 0.00020 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@100 | 363 | 692 | 10% | 0.64 | 0.55 | 0.49 | 0.69 | 0.32 | 0.78 | 100% | 349 | 551 | 0% | 0.00019 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@100 | 369 | 730 | 10% | 0.64 | 0.54 | 0.49 | 0.70 | 0.32 | 0.78 | 100% | 357 | 594 | 0% | 0.00048 |

# Wins and losses against all three backends

## role_semantic

### vector+lexical+graph rerank=cohere/rerank-5-fast@100 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Anu Jain · Founder & Principal Designer @ Atelier Oleana; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Nitya Noronha · Head of Design @ Stealth Startup  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce
- **losse** -0.10: "ex-Oracle sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✗ Holly Roland · Advisory Partner @ Cota Capital; ✓ Elay Cohen · CEO & Co-Founder @ SalesHood; ✗ Isis Guerrero · Distributor Account Coordinator @ Allbirds  
  all three: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Nick Aprile · Regional Sales Director, Tech Strat @ Salesforce; ✗ Lisa Z. · Lead Sales Engineer @ Gong

### vector+lexical+graph rerank=mongodb/rerank-3-lite@100 (R@5)
- **win** +0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Veronica Peña · Customer Success Manager @ Notion; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.33: "ex-Apple design leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Richard Haig · Senior Validation Engineer @ Dolby Laboratories  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

### vector+lexical+graph rerank=mongodb/rerank-2.5@100 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.33: "ex-Apple design leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Richard Haig · Senior Validation Engineer @ Dolby Laboratories  
  all three: ✓ Matt F. · Sr Director of Product Design @ Turo; ✗ Kyu Lee · Senior Product Designer @ DoorDash; ✓ Phill Simon · Creative Director @ Flixr
- **losse** -0.18: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

## synthetic company/graph

### vector+lexical+graph rerank=cohere/rerank-5-fast@100 (R@5)
- **win** +0.04: "companies that hired former Yahoo! employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✗ Uber · Internet Marketplace Platforms; ✓ Wells Fargo · Financial Services; ✗ Airbnb · Software Development  
  all three: ✓ Wells Fargo · Financial Services; ✗ Uber · Internet Marketplace Platforms; ✗ Airbnb · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3-lite@100 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✓ Databricks · Software Development; ✓ Okta · Software Development; ✓ DoorDash · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✗ Scale AI · Software Development; ✗ Handshake · Software Development; ✗ Salesforce · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-2.5@100 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✓ Airbnb · Software Development; ✓ DoorDash · Software Development; ✓ Autodesk · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.33: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✗ Salesforce · Software Development; ✗ Uber · Internet Marketplace Platforms; ✗ Scale AI · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

## synthetic person/graph

### vector+lexical+graph rerank=cohere/rerank-5-fast@100 (R@5)
- **win** +0.67: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✗ Jared Sires · GTM @ Anthropic; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Dmitriy Lyan · Founding Partner @ Aliveness Ventures  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@100: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-3-lite@100 (R@5)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Jared Sires · GTM @ Anthropic; ✓ Kerry O'Brien · Partner @ MV Technology Partners  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@100: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-2.5@100 (R@5)
- **win** +0.33: "ex-Amazon Music alumni"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✓ Kerry O'Brien · Partner @ MV Technology Partners; ✗ Jared Sires · GTM @ Anthropic  
  all three: ✗ Ben Miller · Staff Product Manager @ Shippo; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Sarah Sangar · Principal Product Manager @ Homeward
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@100: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki
