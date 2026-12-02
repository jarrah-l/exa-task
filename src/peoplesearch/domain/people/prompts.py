"""Domain guidance and worked examples for the LLM query parser.

The schema, per-kind instructions and general rules come from core/parsing.render_prompt; this holds
only what is specific to how people and companies are modelled here. The examples demonstrate the
general rules (a gloss for a category, a soft vague qualifier, a former employer), not any one query.
"""

GUIDANCE = """\
Notes:
- employer/company/school values are names as a user would write them ("Google", "Stanford University").
- title is the role as the user phrased it, one short phrase, matched semantically; seniority and function refine it.
- Companies described by their people use staff_past_employer, staff_school or founder_school; "hired from X" describes their staff.
- "companies like X" is similar_company with X's name and a short description of what X does."""

EXAMPLES: list[tuple[str, dict]] = [
    ("engineers at large fintech companies in Berlin", {
        "target": "person",
        "constraints": [
            {"field": "title", "op": "match", "value": ["engineer"], "temporal": "current", "required": True},
            {"field": "employer_industry", "op": "match", "value": ["financial technology"],
             "temporal": "current", "required": True},
            {"field": "employer_size", "op": "range", "value": [1000, None], "temporal": "current",
             "required": False},
            {"field": "location", "op": "match", "value": ["berlin"], "required": True},
        ],
        "text_query": None,
        "semantic_text": "An engineer at a large financial technology company in Berlin.",
    }),
    ("experienced people who used to work at openai", {
        "target": "person",
        "constraints": [
            {"field": "employer", "op": "in", "value": ["OpenAI"], "temporal": "former", "required": True},
            {"field": "years_experience", "op": "range", "value": [10, None], "required": False},
        ],
        "text_query": None,
        "semantic_text": "An experienced professional who previously worked at OpenAI.",
    }),
    ("ai startups with under 50 people", {
        "target": "company",
        "constraints": [
            {"field": "industry", "op": "match", "value": ["artificial intelligence"], "required": True},
            {"field": "headcount", "op": "range", "value": [None, 50], "required": True},
        ],
        "text_query": None,
        "semantic_text": "An artificial intelligence startup with fewer than 50 employees.",
    }),
    ("top 10 companies that hired the most people from Google", {
        "target": "company",
        "constraints": [
            {"field": "staff_past_employer", "op": "in", "value": ["Google"], "required": True, "aggregate": "count"},
        ],
        "text_query": None,
        "semantic_text": "A company whose staff includes many people who previously worked at Google.",
        "limit": 10,
    }),
]
