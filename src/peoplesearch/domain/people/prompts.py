"""Domain guidance and few-shot examples for the LLM query parser (the schema itself comes from the catalog)."""

GUIDANCE = """\
Guidance:
- Prefer structured fields over text_query whenever a field fits; put only the leftover intent in text_query.
- employer/company/school values are names as a user would write them ("Google", "Stanford University").
- title values are phrases found in job titles; include common variants (e.g. "software engineer", "developer").
- Use seniority only for level words (senior, director, VP, head, chief, founder); use title for role names.
- "former X" / "used to work at X" / "left X" means temporal=former on employer X. "at X" means current.
- Role words that describe the same job as an employer share its temporal.
- Companies described by their people use staff_past_employer ("companies that hired ex-Uber engineers"),
  staff_school ("companies with Stanford alumni") or founder_school ("startups founded by MIT grads").
- "companies like X" means similar_company with X's name and a short description of what X does.
- Industry words ("hedge fund", "insurance", "bank") go in employer_industry (people) or industry (companies).
- Never invent constraints the query does not state.
"""

EXAMPLES: list[tuple[str, dict]] = [
    ("senior backend engineers in Berlin", {
        "target": "person",
        "constraints": [
            {"field": "title", "op": "match", "value": ["backend engineer", "backend developer", "software engineer"],
             "temporal": "current", "required": True},
            {"field": "seniority", "op": "in", "value": ["Senior"], "temporal": "current", "required": False},
            {"field": "location", "op": "match", "value": ["berlin"], "required": True},
        ],
        "text_query": "backend systems, APIs, distributed services",
    }),
    ("people who worked at openai and have since left to found startups", {
        "target": "person",
        "constraints": [
            {"field": "employer", "op": "in", "value": ["OpenAI"], "temporal": "former", "required": True},
            {"field": "title", "op": "match", "value": ["founder", "co-founder"], "temporal": "current", "required": True},
        ],
        "text_query": None,
    }),
    ("head of AI at companies similar to pitchbook", {
        "target": "person",
        "constraints": [
            {"field": "title", "op": "match", "value": ["head of ai", "head of machine learning", "vp ai"],
             "temporal": "current", "required": True},
            {"field": "similar_company", "op": "similar",
             "value": {"name": "PitchBook", "description": "financial data and research on private capital markets"},
             "temporal": "current", "required": True},
        ],
        "text_query": None,
    }),
    ("email marketing companies similar to reply.io", {
        "target": "company",
        "constraints": [
            {"field": "similar_company", "op": "similar",
             "value": {"name": "Reply.io", "description": "sales engagement and cold email outreach automation"},
             "required": False},
        ],
        "text_query": "email marketing and outreach automation software",
    }),
]
