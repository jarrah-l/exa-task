"""Read-only view of the people and company corpus, used to compute ground truth and to show records to the LLM judge.

This module deliberately reads the raw dataset (people_sf_5k.jsonl) rather than the
pipeline's databases, so the eval's notion of truth can't inherit a pipeline bug.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Person:
    id: str
    name: str
    headline: str
    summary: str
    location: str
    current_titles: list[str] = field(default_factory=list)
    current_companies: list[str] = field(default_factory=list)
    current_company_ids: list[str] = field(default_factory=list)
    current_industries: list[str] = field(default_factory=list)
    past_companies: list[str] = field(default_factory=list)
    schools: list[str] = field(default_factory=list)
    management_level: str = ""
    department: str = ""
    raw: dict = field(default_factory=dict, repr=False)

    @property
    def all_companies(self) -> list[str]:
        return self.current_companies + self.past_companies


def _is_current(position: dict) -> bool:
    # "Current" means any experience row flagged active. People often hold several
    # current roles (e.g. founder + board member), and active_experience_company_id
    # disagrees with these rows for ~700 people, so we don't use that field.
    return str(position.get("active_experience")) == "1"


def _linkedin_key(r: dict) -> str:
    return (r.get("linkedin_url") or "").strip().rstrip("/").lower()


def load_people(path: str | Path) -> dict[str, Person]:
    """One Person per real profile: duplicates of a LinkedIn URL are dropped (see person_aliases)."""
    people = {}
    seen_urls = set()
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            url = _linkedin_key(r)
            if url and url in seen_urls:
                continue
            seen_urls.add(url)
            experience = r.get("experience") or []
            current = [e for e in experience if _is_current(e)]
            current_names = _unique(e.get("company_name") for e in current)
            past_names = _unique(e.get("company_name") for e in experience if not _is_current(e))
            person = Person(
                id=str(r["id"]),
                name=r.get("full_name") or "",
                headline=r.get("headline") or "",
                summary=r.get("summary") or "",
                location=r.get("location_full") or "",
                current_titles=_unique(e.get("position_title") for e in current),
                current_companies=current_names,
                current_company_ids=_unique(str(e.get("company_id")) for e in current if e.get("company_id")),
                current_industries=_unique(e.get("company_industry") for e in current),
                # A company you're at now isn't also a "past" company, even if you had an earlier stint there.
                past_companies=[c for c in past_names if c not in current_names],
                schools=_unique(e.get("institution_name") for e in (r.get("education") or [])),
                management_level=r.get("active_experience_management_level") or "",
                department=r.get("active_experience_department") or "",
                raw=r,
            )
            people[person.id] = person
    return people


def person_aliases(path: str | Path) -> dict[str, str]:
    """Duplicate person id -> canonical id.

    Some profiles appear under 2-3 ids with identical content. Like the service's ingest, we keep
    the first id per LinkedIn URL in file order as canonical, so both sides agree on which id a
    person is known by. Must stay in step with the ingest rule in src/peoplesearch.
    """
    aliases, first_id = {}, {}
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            pid, url = str(r["id"]), _linkedin_key(r)
            if not url:
                continue
            if url in first_id:
                aliases[pid] = first_id[url]
            else:
                first_id[url] = pid
    return aliases


@dataclass
class Company:
    id: str
    name: str
    industry: str
    type: str
    size_range: str
    employees_count: int | None
    founded_year: int | None
    keywords: list[str]
    description: str
    raw: dict = field(default_factory=dict, repr=False)


def _to_int(value) -> int | None:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def load_companies(path: str | Path) -> dict[str, Company]:
    companies = {}
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            c = Company(
                id=str(r.get("cs_company_id") or r["company_id"]),
                name=r.get("company_name") or "",
                industry=r.get("industry") or "",
                type=r.get("type") or "",
                size_range=r.get("size_range") or "",
                employees_count=_to_int(r.get("employees_count")),
                founded_year=_to_int(r.get("founded_year")),
                keywords=[k for k in (r.get("categories_and_keywords") or []) if isinstance(k, str)],
                description=r.get("description") or "",
                raw=r,
            )
            companies[c.id] = c
    return companies


def annual_revenue_usd(c: Company) -> float | None:
    # revenue_annual is a dict keyed by data source; take the first USD figure.
    for source in (c.raw.get("revenue_annual") or {}).values():
        if isinstance(source, dict) and source.get("annual_revenue_currency") == "USD":
            return source.get("annual_revenue")
    return None


def company_card(c: Company, max_description_chars: int = 800) -> str:
    """A compact plain-text rendering of a company for the LLM judge."""
    r = c.raw
    revenue = annual_revenue_usd(c)
    funding = r.get("funding_rounds") or []
    competitors = [x.get("company_name") for x in (r.get("competitors") or [])[:8] if isinstance(x, dict)]
    lines = [
        f"Name: {c.name}",
        f"Website: {r.get('website') or r.get('website_domain') or ''}",
        f"Industry: {c.industry}",
        f"Type: {c.type}; ownership: {r.get('ownership_status') or 'unknown'}; public: {r.get('is_public')}; ticker: {r.get('stock_ticker') or 'none'}",
        f"HQ: {r.get('hq_full_address') or r.get('hq_city') or ''}",
        f"Size: {c.size_range}; employees: {c.employees_count}; founded: {c.founded_year}",
        f"Annual revenue (USD): {revenue if revenue is not None else 'unknown'}",
        f"Funding rounds: {len(funding)}; B2B: {r.get('is_b2b')}",
        f"Keywords: {', '.join(c.keywords[:25])}",
        f"Competitors: {', '.join(x for x in competitors if x)}",
        f"Description: {c.description[:max_description_chars]}",
    ]
    return "\n".join(lines)


def _unique(values) -> list[str]:
    seen = []
    for v in values:
        if v and v not in seen:
            seen.append(v)
    return seen


def person_card(p: Person, max_positions: int = 8, max_summary_chars: int = 600) -> str:
    """A compact plain-text rendering of a person for the LLM judge."""
    r = p.raw
    lines = [
        f"Name: {p.name}",
        f"Location: {p.location}",
        f"Headline: {p.headline}",
    ]
    if p.summary:
        lines.append(f"Summary: {p.summary[:max_summary_chars]}")
    lines.append("Experience (most recent first):")
    # Source order isn't chronological: show current roles first, then newest first.
    positions = sorted(r.get("experience") or [],
                       key=lambda e: (_is_current(e), _to_int(e.get("date_from_year")) or 0), reverse=True)
    for e in positions[:max_positions]:
        when = f"{e.get('date_from') or '?'} to {e.get('date_to') or 'present'}"
        status = "CURRENT" if _is_current(e) else "past"
        company_bits = ", ".join(
            str(x) for x in [e.get("company_industry"), e.get("company_size_range"), e.get("company_hq_city")] if x
        )
        lines.append(f"  - [{status}] {e.get('position_title')} at {e.get('company_name')} ({company_bits}); {when}")
    if r.get("education"):
        lines.append("Education:")
        for ed in r["education"]:
            years = "-".join(str(y) for y in [ed.get("date_from_year"), ed.get("date_to_year")] if y)
            lines.append(f"  - {ed.get('institution_name')}: {ed.get('degree') or ''} {years}".rstrip())
    if r.get("publications"):
        titles = [pub.get("title") for pub in r["publications"][:5] if isinstance(pub, dict)]
        lines.append("Publications: " + "; ".join(t for t in titles if t))
    if r.get("certifications"):
        names = [c.get("title") or c.get("name") for c in r["certifications"][:5] if isinstance(c, dict)]
        lines.append("Certifications: " + "; ".join(n for n in names if n))
    return "\n".join(lines)


def matches_any(pattern: str, texts: list[str]) -> bool:
    regex = re.compile(pattern, re.IGNORECASE)
    return any(regex.search(t or "") for t in texts)
