# Backend ablation

## role_semantic (45 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 29 | 118 | 2% | 0.41 | 0.25 | 0.36 | 0.39 | 0.28 | 0.52 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 404 | 562 | 2% | 0.49 | 0.30 | 0.39 | 0.41 | 0.28 | 0.52 | 352 | 404 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 342 | 507 | 2% | 0.49 | 0.32 | 0.39 | 0.42 | 0.28 | 0.52 | 299 | 368 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 392 | 599 | 2% | 0.50 | 0.30 | 0.39 | 0.42 | 0.28 | 0.52 | 330 | 528 | 0% | 0.00020 |

## synthetic (all answerable) (269 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 19 | 104 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 378 | 499 | 1% | 0.71 | 0.66 | 0.52 | 0.81 | 0.34 | 0.88 | 335 | 403 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 318 | 502 | 1% | 0.71 | 0.66 | 0.53 | 0.81 | 0.34 | 0.88 | 275 | 420 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 339 | 554 | 1% | 0.71 | 0.66 | 0.52 | 0.81 | 0.34 | 0.88 | 293 | 477 | 0% | 0.00014 |

## synthetic company/graph (15 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 61 | 162 | 0% | 0.75 | 0.44 | 0.64 | 0.65 | 0.45 | 0.80 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 412 | 533 | 0% | 0.73 | 0.43 | 0.62 | 0.65 | 0.45 | 0.80 | 311 | 414 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 314 | 402 | 0% | 0.73 | 0.42 | 0.63 | 0.66 | 0.45 | 0.80 | 240 | 287 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 329 | 464 | 0% | 0.71 | 0.40 | 0.63 | 0.65 | 0.45 | 0.80 | 262 | 304 | 0% | 0.00008 |

## synthetic company/no_answer (10 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 12 | 14 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 12 | 21 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 11 | 12 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 15 | 21 | 100% | – | – | – | – | – | – | 100% |

## synthetic company/text (48 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 25 | 75 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 364 | 443 | 0% | – | – | – | – | – | – | 318 | 373 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 305 | 513 | 0% | – | – | – | – | – | – | 264 | 442 | 0% | 0.00004 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 325 | 421 | 0% | – | – | – | – | – | – | 276 | 327 | 0% | 0.00011 |

## synthetic person/graph (75 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.00 | 16 | 4% | 0.70 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 322 | 413 | 4% | 0.71 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 | 311 | 401 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 262 | 506 | 4% | 0.70 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 | 253 | 506 | 0% | 0.00003 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 305 | 512 | 4% | 0.71 | 0.71 | 0.50 | 0.84 | 0.32 | 0.90 | 287 | 502 | 0% | 0.00008 |

## synthetic person/hybrid (103 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 30 | 125 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 392 | 525 | 0% | – | – | – | – | – | – | 346 | 411 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 336 | 518 | 0% | – | – | – | – | – | – | 284 | 398 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 363 | 582 | 0% | – | – | – | – | – | – | 310 | 499 | 0% | 0.00019 |

## synthetic person/no_answer (20 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty |
|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 4.75 | 6.05 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 4.60 | 5.96 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 4.00 | 4.83 | 100% | – | – | – | – | – | – | 100% |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 4.50 | 7.88 | 100% | – | – | – | – | – | – | 100% |

## synthetic person/text (28 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 75 | 132 | 0% | – | – | – | – | – | – | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 434 | 494 | 0% | – | – | – | – | – | – | 343 | 394 | 0% | 0.00009 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 381 | 433 | 0% | – | – | – | – | – | – | 283 | 344 | 0% | 0.00008 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 398 | 508 | 0% | – | – | – | – | – | – | 301 | 368 | 0% | 0.00021 |

## all queries (344 queries)

| variant | p50 ms | p95 ms | empty | P@5 | R@5 | P@10 | R@10 | P@20 | R@20 | correctly empty | rerank p50 ms | rerank p95 ms | fallback | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vector+lexical+graph | 18 | 104 | 10% | 0.61 | 0.52 | 0.47 | 0.67 | 0.32 | 0.76 | 100% | – | – | – | – |
| vector+lexical+graph rerank=cohere/rerank-5-fast@20 | 375 | 499 | 10% | 0.64 | 0.54 | 0.48 | 0.68 | 0.32 | 0.76 | 100% | 339 | 404 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-3-lite@20 | 318 | 486 | 10% | 0.64 | 0.55 | 0.48 | 0.68 | 0.32 | 0.76 | 100% | 280 | 402 | 0% | 0.00006 |
| vector+lexical+graph rerank=mongodb/rerank-2.5@20 | 340 | 557 | 10% | 0.64 | 0.54 | 0.48 | 0.68 | 0.32 | 0.76 | 100% | 298 | 491 | 0% | 0.00015 |

# Wins and losses against all three backends

## role_semantic

### vector+lexical+graph rerank=cohere/rerank-5-fast@20 (R@5)
- **win** +0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.10: "ex-Uber data and analytics people"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✗ Brady Watkinson · Senior Software Engineer @ Zip; ✓ Yijun Z. · Founding Engineer @ Dealops; ✓ Pablo Felgueres · Research Engineer @ Harvey  
  all three: ✗ Brady Watkinson · Senior Software Engineer @ Zip; ✓ Pablo Felgueres · Research Engineer @ Harvey; ✓ DPhil. Gabriel Durkin · Senior Manager @ Google
- **losse** -0.09: "ex-Google product leaders"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Toria Emery · Senior Principal UX & Content Designer Freelance @ Autodesk; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly  
  all three: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✗ Darren Delaye · Principal Product Designer @ DoorDash

### vector+lexical+graph rerank=mongodb/rerank-3-lite@20 (R@5)
- **win** +0.67: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ Veronica Peña · Customer Success Manager @ Notion  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **losse** -0.09: "ex-Google product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✗ Darren Delaye · Principal Product Designer @ DoorDash  
  all three: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✗ Darren Delaye · Principal Product Designer @ DoorDash
- **losse** -0.09: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Melinda Yang · Senior Product Designer @ Eventbrite; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

### vector+lexical+graph rerank=mongodb/rerank-2.5@20 (R@5)
- **win** +0.50: "sales leaders at Databricks"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Johnny Khoury · Vice President, Digital Natives @ Databricks  
  all three: ✗ Vidhi Agrawal · Director, Commercialization @ Databricks; ✓ Ozii Obiyo · Sales Leader, Startups @ Databricks; ✗ Michael Vincent · Sales Enablement Manager - Field Onboarding @ Databricks
- **win** +0.33: "ex-LinkedIn sales leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✓ April Campbell · Director, Revenue and Customer Systems @ Checkr, Inc.  
  all three: ✗ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow; ✗ Walfre Cruz · Manager, Outcomes Architects @ Notion; ✗ David Sakamoto · SVP of Customer Success @ Sigma
- **losse** -0.09: "ex-Google product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✗ Darren Delaye · Principal Product Designer @ DoorDash  
  all three: ✗ Calvin Chang · Director of Product Marketing @ GitHub; ✗ Himanshu Vasishth · Head of Coda Product Engineering @ Grammarly; ✗ Darren Delaye · Principal Product Designer @ DoorDash
- **losse** -0.09: "ex-Amazon product leaders"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✗ Su Kyeong Ku · Principal Product Designer (Founding member) @ PricerQX; ✗ Melinda Yang · Senior Product Designer @ Eventbrite  
  all three: ✓ Brendan Berry · Director of Product Management @ Chime; ✗ Shyam Sundar · Head of Engineering, data & AI @ Stord; ✓ Shiv Ramanna · Senior Director, Product Management - AgentForce @ Salesforce

## synthetic company/graph

### vector+lexical+graph rerank=cohere/rerank-5-fast@20 (R@5)
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development

### vector+lexical+graph rerank=mongodb/rerank-3-lite@20 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✓ Databricks · Software Development; ✓ Okta · Software Development; ✓ DoorDash · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.17: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.09: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✗ Scale AI · Software Development; ✗ Handshake · Software Development; ✗ Salesforce · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

### vector+lexical+graph rerank=mongodb/rerank-2.5@20 (R@5)
- **win** +0.02: "companies that hired former Salesforce employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✓ Airbnb · Software Development; ✓ Autodesk · Software Development; ✓ DoorDash · Software Development  
  all three: ✓ DoorDash · Software Development; ✓ Airbnb · Software Development; ✓ Databricks · Software Development
- **losse** -0.33: "companies that hired former Cognizant Technology Solutions employees"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✓ Salesforce · Software Development; ✗ Docusign · Software Development; ✗ Databricks · Software Development  
  all three: ✓ Salesforce · Software Development; ✗ Databricks · Software Development; ✗ Docusign · Software Development
- **losse** -0.18: "companies with ex-Georgia Institute of Technology people on staff"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✗ Salesforce · Software Development; ✗ Uber · Internet Marketplace Platforms; ✗ Handshake · Software Development  
  all three: ✗ Uber · Internet Marketplace Platforms; ✗ Salesforce · Software Development; ✓ Stealth Startup · Technology, Information and Internet

## synthetic person/graph

### vector+lexical+graph rerank=cohere/rerank-5-fast@20 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.14: "people who used to work at New Relic, Inc."  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✓ Gerard James Roy · Enterprise GTM @ Vapi; ✓ Kasia Rzepnikowska · Managing Partner @ KB&A Accounting; ✓ Jen Shumann Chang · VP of Partnerships @ Vercel  
  all three: ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Terri Lomax · Senior Customer Success Manager @ Zendesk
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=cohere/rerank-5-fast@20: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-3-lite@20 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.03: "ex-PwC alumni"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✓ Laura Guilbert · Head of Data Science & Analytics @ Mainstay; ✗ Alex Southworth · Advisor @ Jetson; ✓ Reema Mitra · Board Member @ Bring Change to Mind (BC2M)  
  all three: ✓ Sachin Chopra · Staff Product Manager @ Checkr, Inc.; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Shuyang Du · Member of Technical Staff @ OpenAI
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-3-lite@20: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki

### vector+lexical+graph rerank=mongodb/rerank-2.5@20 (R@5)
- **win** +0.17: "people who used to work at Massachusetts Institute of Technology"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Samuel G. Rodriques · Chief Executive Officer @ Edison Scientific  
  all three: ✗ Neal Grigsby · Senior Manager of Product Management, Unity Education @ Unity; ✓ Ekin Akyürek · Member of Technical Staff @ OpenAI; ✓ Ferran Hueto Puig · Co-Founder and CEO @ Stealth
- **win** +0.14: "people who used to work at New Relic, Inc."  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✓ Gerard James Roy · Enterprise GTM @ Vapi; ✓ Kasia Rzepnikowska · Managing Partner @ KB&A Accounting; ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty  
  all three: ✓ Jess Bocci · Principal - Strategic Customer Success Manager @ PagerDuty; ✓ Kevin Rauen · Director, Equity Operations @ Dropbox; ✗ Terri Lomax · Senior Customer Success Manager @ Zendesk
- **losse** -0.20: "Tanvi Kothari's colleagues at Webflow"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✓ Vivian Hoang · SEO Lead @ Webflow; ✗ Tanvi Kothari · Senior Engineering Manager, Data @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow  
  all three: ✓ Vivian Hoang · SEO Lead @ Webflow; ✓ Vlad Magdalin · Co-founder & Chief Innovation Officer @ Webflow; ✓ Kayla Rosen · Senior Revenue Enablement Program Manager, Revenue Excellence @ Webflow
- **losse** -0.14: "Lauren M.'s colleagues at Cisco Meraki"  
  vector+lexical+graph rerank=mongodb/rerank-2.5@20: ✗ Lauren M. · Select Account Executive - West @ Cisco Meraki; ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki  
  all three: ✓ Philip Coburn · Demo Engineer @ Cisco Meraki; ✓ Oren Brigg · Product Manager, API and ecosystem @ Cisco Meraki; ✓ Alex Katsman · Director of Product Management @ Cisco Meraki
