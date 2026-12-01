"""Domain guidance and few-shot examples for the LLM query parser (the schema itself comes from the catalog)."""

GUIDANCE = """\
Guidance:
- Prefer structured fields over text_query whenever a field fits; put only the leftover intent in text_query.
- employer/company/school values are names as a user would write them ("Google", "Stanford University").
- title is the role as the user phrased it ("sales leader", "backend engineer", "head of AI"). It is matched
  semantically against job descriptions, so give one short phrase; do not list title variants or synonyms.
- seniority and function use the allowed values only. When a title is also given they refine ranking, so set
  required=false; make them required only when the level/department is the whole ask ("executives in fintech").
- "former X" / "used to work at X" / "left X" means temporal=former on employer X. "at X" means current.
- Role words that describe the same job as an employer share its temporal.
- Companies described by their people use staff_past_employer ("companies that hired ex-Uber engineers"),
  staff_school ("companies with Stanford alumni") or founder_school ("startups founded by MIT grads").
- "companies like X" means similar_company with X's name and a short description of what X does.
- Industry words ("hedge fund", "insurance", "bank") go in employer_industry (people) or industry (companies).
- "hire/hired from X" describes the company's staff: staff_past_employer X. When the user asks which companies
  have the most such people, or how many, add aggregate "count" to that constraint; "top N" sets limit N.
- Never invent constraints the query does not state.
"""

EXAMPLES: list[tuple[str, dict]] = [
    ("senior backend engineers in Berlin", {
        "target": "person",
        "constraints": [
            {"field": "title", "op": "match", "value": ["backend engineer"], "temporal": "current", "required": True},
            {"field": "seniority", "op": "in", "value": ["Senior"], "temporal": "current", "required": False},
            {"field": "location", "op": "match", "value": ["berlin"], "required": True},
        ],
        "text_query": "backend systems, APIs, distributed services",
    }),
    ("people who worked at openai and have since left to found startups", {
        "target": "person",
        "constraints": [
            {"field": "employer", "op": "in", "value": ["OpenAI"], "temporal": "former", "required": True},
            {"field": "title", "op": "match", "value": ["founder"], "temporal": "current", "required": True},
        ],
        "text_query": None,
    }),
    ("head of AI at companies similar to pitchbook", {
        "target": "person",
        "constraints": [
            {"field": "title", "op": "match", "value": ["head of AI"], "temporal": "current", "required": True},
            {"field": "seniority", "op": "in", "value": ["Head", "President/Vice President", "C-Level"],
             "temporal": "current", "required": False},
            {"field": "similar_company", "op": "similar",
             "value": {"name": "PitchBook", "description": "financial data and research on private capital markets"},
             "temporal": "current", "required": True},
        ],
        "text_query": None,
    }),
    ("sales leaders at salesforce", {
        "target": "person",
        "constraints": [
            {"field": "employer", "op": "in", "value": ["Salesforce"], "temporal": "current", "required": True},
            {"field": "title", "op": "match", "value": ["sales leader"], "temporal": "current", "required": True},
            {"field": "seniority", "op": "in", "value": ["Director", "Head", "President/Vice President", "C-Level"],
             "temporal": "current", "required": False},
            {"field": "function", "op": "in", "value": ["Sales"], "temporal": "current", "required": False},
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
    ("top 10 companies that hired the most people from Google", {
        "target": "company",
        "constraints": [
            {"field": "staff_past_employer", "op": "in", "value": ["Google"], "required": True, "aggregate": "count"},
        ],
        "text_query": None,
        "limit": 10,
    }),
]
