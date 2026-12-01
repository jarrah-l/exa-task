"""Field catalog and entity types for the people + companies domain."""

from __future__ import annotations

from peoplesearch.core.catalog import Backend, Expansion, FieldCatalog, FieldKind, FieldSpec
from peoplesearch.core.domain import EntitySpec
from peoplesearch.core.plan import Op

from .vocab import FUNCTION_TERMS, SENIORITY_LEVELS, SENIORITY_TERMS

PERSON, COMPANY = "person", "company"
PERSON_COLLECTION, COMPANY_COLLECTION = "person_chunks", "company_docs"

ENTITIES = {
    PERSON: EntitySpec(PERSON, "individual people (profiles, employees, executives...)", PERSON_COLLECTION,
                       # Profile chunks describe the person now; position chunks carry their own is_current.
                       temporal_where={"current": "is_current = true", "past": "is_current = false",
                                       "former": "is_current = false"}),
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
              scope=JOB, temporal=True, example='["Google"]', kind=FieldKind.ENTITY),
    # The role is matched semantically (embeddings + BM25 over job and profile text), not by title
    # keywords, so "sales leader" finds "VP, Commercial Sales" without enumerating title variants.
    FieldSpec("title", Backend.TEXT, "the role/job the person does, as the user phrased it (matched semantically)",
              (Op.MATCH,), (PERSON,), scope=JOB, temporal=True, example='["backend engineer"]', kind=FieldKind.TEXT),
    FieldSpec("seniority", Backend.GRAPH, "seniority level of the role", (Op.IN,), (PERSON,),
              scope=JOB, temporal=True, allowed_values=SENIORITY_LEVELS, value_aliases=SENIORITY_TERMS, kind=FieldKind.CLOSED),
    FieldSpec("function", Backend.GRAPH, "department/function of the role", (Op.IN,), (PERSON,),
              scope=JOB, temporal=True, allowed_values=FUNCTIONS,
              value_aliases={term: (value,) for term, value in FUNCTION_TERMS.items()}, kind=FieldKind.CLOSED),
    FieldSpec("employer_industry", Backend.GRAPH, "industry keywords of the employer", (Op.MATCH,), (PERSON,),
              scope=JOB, temporal=True, example='["insurance"]', kind=FieldKind.TAGS, vocab="company_tags"),
    FieldSpec("employer_size", Backend.GRAPH, "employer headcount range", (Op.RANGE,), (PERSON,),
              scope=JOB, temporal=True, example="[50, 500]", kind=FieldKind.NUMBER),
    # ---- person: education ----
    FieldSpec("school", Backend.GRAPH, "school/university attended", (Op.IN,), (PERSON,), scope=EDU,
              example='["Stanford University"]', kind=FieldKind.ENTITY),
    FieldSpec("degree", Backend.GRAPH, "degree keywords", (Op.MATCH,), (PERSON,), scope=EDU,
              example='["phd", "doctor"]', kind=FieldKind.TEXT),
    FieldSpec("graduation_year", Backend.GRAPH, "year range the education ended", (Op.RANGE,), (PERSON,),
              scope=EDU, example="[2000, 2010]", kind=FieldKind.NUMBER),
    # ---- person: profile ----
    FieldSpec("location", Backend.GRAPH, "where the person is based (city, region, country)", (Op.MATCH,),
              (PERSON,), example='["berlin"]', kind=FieldKind.PLACE),
    FieldSpec("years_experience", Backend.GRAPH, "total years of work experience, in years", (Op.RANGE,),
              (PERSON,), example="[5, null]", kind=FieldKind.NUMBER),
    # ---- company ----
    FieldSpec("industry", Backend.GRAPH, "company industry/category keywords", (Op.MATCH,), (COMPANY,), example='["insurance"]', kind=FieldKind.TAGS, vocab="company_tags"),
    FieldSpec("headcount", Backend.GRAPH, "company employee count range", (Op.RANGE,), (COMPANY,), kind=FieldKind.NUMBER),
    FieldSpec("founded_year", Backend.GRAPH, "year range the company was founded", (Op.RANGE,), (COMPANY,), kind=FieldKind.NUMBER),
    FieldSpec("total_funding", Backend.GRAPH, "total funding raised in USD", (Op.RANGE,), (COMPANY,), example="[2000000, null]", kind=FieldKind.NUMBER),
    FieldSpec("revenue", Backend.GRAPH, "annual revenue in USD", (Op.RANGE,), (COMPANY,), kind=FieldKind.NUMBER),
    FieldSpec("company_location", Backend.GRAPH, "where the company is headquartered", (Op.MATCH,), (COMPANY,), kind=FieldKind.PLACE),
    FieldSpec("company", Backend.GRAPH, "specific companies by name", (Op.IN,), (COMPANY,), kind=FieldKind.ENTITY),
    # Companies described through their people ("companies that hired ex-Uber engineers").
    FieldSpec("staff_past_employer", Backend.GRAPH,
              "a current employee previously worked at one of these companies", (Op.IN,), (COMPANY,),
              example='["Uber"]', kind=FieldKind.ENTITY),
    FieldSpec("staff_school", Backend.GRAPH, "a current employee attended one of these schools", (Op.IN,),
              (COMPANY,), example='["Stanford University"]', kind=FieldKind.ENTITY),
    FieldSpec("founder_school", Backend.GRAPH, "a current founder attended one of these schools", (Op.IN,),
              (COMPANY,), example='["Stanford University"]', kind=FieldKind.ENTITY),
    # ---- either: resolved by searching company descriptions, then joined in the graph ----
    FieldSpec("similar_company", Backend.EXPAND,
              "companies similar to an example company (give its name and a one-line description)",
              (Op.SIMILAR,), (PERSON, COMPANY), temporal=True,
              expansion=Expansion(COMPANY_COLLECTION, {PERSON: "employer", COMPANY: "company"}),
              example='{"name": "PitchBook", "description": "private market financial data platform"}', kind=FieldKind.EXEMPLAR),
    # ---- free text ----
    FieldSpec("topic", Backend.TEXT, "skills, topics, products, things worked on or written about",
              (Op.MATCH,), (PERSON, COMPANY), kind=FieldKind.TEXT),
)
