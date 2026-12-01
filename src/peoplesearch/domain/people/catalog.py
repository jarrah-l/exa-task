"""Field catalog and entity types for the people + companies domain."""

from __future__ import annotations

from peoplesearch.core.catalog import Backend, Expansion, FieldCatalog, FieldSpec
from peoplesearch.core.domain import EntitySpec
from peoplesearch.core.plan import Op

from .vocab import SENIORITY_LEVELS

PERSON, COMPANY = "person", "company"
PERSON_COLLECTION, COMPANY_COLLECTION = "person_chunks", "company_docs"

ENTITIES = {
    PERSON: EntitySpec(PERSON, "individual people (profiles, employees, executives...)", PERSON_COLLECTION),
    # Only real company records are results; stub employers exist for joins and expansion only.
    COMPANY: EntitySpec(COMPANY, "companies / organisations", COMPANY_COLLECTION, text_where="in_corpus = true"),
}

FUNCTIONS = (
    "Engineering and Technical", "General Management", "Marketing", "Sales", "Consulting", "Product",
    "Finance & Accounting", "Design", "Operations", "Education", "Research", "Project Management",
    "Human Resources", "Legal", "Customer Service", "Administrative", "Medical", "Real Estate", "Trades", "Other",
)

# Scopes group constraints that must hold on the same related record (see core.catalog.FieldSpec).
JOB, EDU = "job", "education"

CATALOG = FieldCatalog.of(
    # ---- person: employment (all fields in scope JOB must match the same position) ----
    FieldSpec("employer", Backend.GRAPH, "company the person works/worked at", (Op.IN,), (PERSON,),
              scope=JOB, temporal=True, example='["Google"]'),
    FieldSpec("title", Backend.GRAPH, "job title keywords/phrases (any may match)", (Op.MATCH,), (PERSON,),
              scope=JOB, temporal=True, relax_order=3, example='["backend engineer", "backend developer"]'),
    FieldSpec("seniority", Backend.GRAPH, "seniority level of the role", (Op.IN,), (PERSON,),
              scope=JOB, temporal=True, allowed_values=SENIORITY_LEVELS, relax_order=2),
    FieldSpec("function", Backend.GRAPH, "department/function of the role", (Op.IN,), (PERSON,),
              scope=JOB, temporal=True, allowed_values=FUNCTIONS, relax_order=3),
    FieldSpec("employer_industry", Backend.GRAPH, "industry keywords of the employer", (Op.MATCH,), (PERSON,),
              scope=JOB, temporal=True, relax_order=4, example='["insurance"]'),
    FieldSpec("employer_size", Backend.GRAPH, "employer headcount range", (Op.RANGE,), (PERSON,),
              scope=JOB, temporal=True, relax_order=1, example="[50, 500]"),
    # ---- person: education ----
    FieldSpec("school", Backend.GRAPH, "school/university attended", (Op.IN,), (PERSON,), scope=EDU,
              example='["Stanford University"]'),
    FieldSpec("degree", Backend.GRAPH, "degree keywords", (Op.MATCH,), (PERSON,), scope=EDU, relax_order=2,
              example='["phd", "doctor"]'),
    FieldSpec("graduation_year", Backend.GRAPH, "year range the education ended", (Op.RANGE,), (PERSON,),
              scope=EDU, relax_order=2, example="[2000, 2010]"),
    # ---- person: profile ----
    FieldSpec("location", Backend.GRAPH, "where the person is based (city, region, country)", (Op.MATCH,),
              (PERSON,), relax_order=0, example='["berlin"]'),
    # ---- company ----
    FieldSpec("industry", Backend.GRAPH, "company industry/category keywords", (Op.MATCH,), (COMPANY,),
              relax_order=3, example='["insurance"]'),
    FieldSpec("headcount", Backend.GRAPH, "company employee count range", (Op.RANGE,), (COMPANY,), relax_order=1),
    FieldSpec("founded_year", Backend.GRAPH, "year range the company was founded", (Op.RANGE,), (COMPANY,),
              relax_order=1),
    FieldSpec("total_funding", Backend.GRAPH, "total funding raised in USD", (Op.RANGE,), (COMPANY,),
              relax_order=1, example="[2000000, null]"),
    FieldSpec("revenue", Backend.GRAPH, "annual revenue in USD", (Op.RANGE,), (COMPANY,), relax_order=1),
    FieldSpec("company_location", Backend.GRAPH, "where the company is headquartered", (Op.MATCH,), (COMPANY,),
              relax_order=0),
    FieldSpec("company", Backend.GRAPH, "specific companies by name", (Op.IN,), (COMPANY,)),
    # ---- either: resolved by searching company descriptions, then joined in the graph ----
    FieldSpec("similar_company", Backend.EXPAND,
              "companies similar to an example company (give its name and a one-line description)",
              (Op.SIMILAR,), (PERSON, COMPANY), temporal=True,
              expansion=Expansion(COMPANY_COLLECTION, {PERSON: "employer", COMPANY: "company"}),
              example='{"name": "PitchBook", "description": "private market financial data platform"}'),
    # ---- free text ----
    FieldSpec("topic", Backend.TEXT, "skills, topics, products, things worked on or written about",
              (Op.MATCH,), (PERSON, COMPANY)),
)
