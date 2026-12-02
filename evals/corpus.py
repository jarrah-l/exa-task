"""Read-only view of the people and company corpus: structured fields for exact truth, and text cards for LLM labelling.

This module deliberately reads the raw dataset (people_sf_5k.jsonl, companies_sf_5k.jsonl) rather
than the pipeline's databases, so the eval's notion of truth can't inherit a pipeline bug.

Records are reduced to the fields we use plus two pre-rendered text cards as they load, and the raw
JSON is dropped. The raw files are ~230 MB, and holding them parsed would take several GB of memory.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Person:
    id: str
    name: str
    location: str
    current_titles: list[str] = field(default_factory=list)
    current_companies: list[str] = field(default_factory=list)
    current_company_ids: list[str] = field(default_factory=list)
    current_industries: list[str] = field(default_factory=list)
    past_companies: list[str] = field(default_factory=list)
    schools: list[str] = field(default_factory=list)
    # Full record for the strong judge (~400 tokens) and a short one for the cheap screener (~150).
    card: str = field(default="", repr=False)
    screen_card: str = field(default="", repr=False)


@dataclass
class Company:
    id: str
    name: str
    industry: str
    size_range: str
    employees_count: int | None
    founded_year: int | None
    blurb: str = field(default="", repr=False)  # one line on what the company does, shown on its employees' cards
    card: str = field(default="", repr=False)
    screen_card: str = field(default="", repr=False)


def _is_current(position: dict) -> bool:
    # "Current" means any experience row flagged active. People often hold several
    # current roles (e.g. founder + board member), and active_experience_company_id
    # disagrees with these rows for ~700 people, so we don't use that field.
    return str(position.get("active_experience")) == "1"


def _linkedin_key(r: dict) -> str:
    return (r.get("linkedin_url") or "").strip().rstrip("/").lower()


def _to_int(value) -> int | None:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _unique(values) -> list[str]:
    seen = []
    for v in values:
        if v and v not in seen:
            seen.append(v)
    return seen


def load_people(path: str | Path, companies: dict | None = None) -> dict[str, Person]:
    """One Person per real profile: duplicates of a LinkedIn URL are dropped (see person_aliases).

    With `companies`, each current job on the card also says what the employer does, when the employer
    is in the company corpus. A person record only carries its employer's coarse industry label, which
    is too little to judge "works in climate tech" or "at a fintech".
    """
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
                location=r.get("location_full") or "",
                current_titles=_unique(e.get("position_title") for e in current),
                current_companies=current_names,
                current_company_ids=_unique(str(e.get("company_id")) for e in current if e.get("company_id")),
                current_industries=_unique(e.get("company_industry") for e in current),
                # A company you're at now isn't also a "past" company, even if you had an earlier stint there.
                past_companies=[c for c in past_names if c not in current_names],
                schools=_unique(e.get("institution_name") for e in (r.get("education") or [])),
            )
            person.card = _person_card(r, companies or {})
            person.screen_card = _person_screen_card(r, person)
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


def load_companies(path: str | Path) -> dict[str, Company]:
    companies = {}
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            c = Company(
                id=str(r.get("cs_company_id") or r["company_id"]),
                name=r.get("company_name") or "",
                industry=r.get("industry") or "",
                size_range=r.get("size_range") or "",
                employees_count=_to_int(r.get("employees_count")),
                founded_year=_to_int(r.get("founded_year")),
            )
            keywords = [k for k in (r.get("categories_and_keywords") or []) if isinstance(k, str)]
            c.blurb = " ".join(filter(None, [(r.get("description") or "")[:180].strip(),
                                             f"(keywords: {', '.join(keywords[:6])})" if keywords else ""]))
            c.card = _company_card(r, c)
            c.screen_card = _company_screen_card(r, c)
            companies[c.id] = c
    return companies


def person_card(p: Person) -> str:
    return p.card


def company_card(c: Company) -> str:
    return c.card


# ---- card rendering ----

def _sorted_positions(r: dict) -> list[dict]:
    # Source order isn't chronological: show current roles first, then newest first.
    return sorted(r.get("experience") or [],
                  key=lambda e: (_is_current(e), _to_int(e.get("date_from_year")) or 0), reverse=True)


def _person_card(r: dict, companies: dict, max_positions: int = 8, max_summary_chars: int = 600) -> str:
    lines = [
        f"Name: {r.get('full_name') or ''}",
        f"Location: {r.get('location_full') or ''}",
        f"Headline: {r.get('headline') or ''}",
    ]
    if r.get("summary"):
        lines.append(f"Summary: {r['summary'][:max_summary_chars]}")
    lines.append("Experience (most recent first):")
    for e in _sorted_positions(r)[:max_positions]:
        when = f"{e.get('date_from') or '?'} to {e.get('date_to') or 'present'}"
        status = "CURRENT" if _is_current(e) else "past"
        company_bits = ", ".join(str(x) for x in [
            e.get("company_industry"), e.get("company_type"), e.get("company_size_range"),
            ", ".join(str(x) for x in [e.get("company_hq_city"), e.get("company_hq_state"), e.get("company_hq_country")] if x),
        ] if x)
        role_bits = ", ".join(str(x) for x in [e.get("department"), e.get("management_level")] if x)
        where = f"; in {e['location']}" if e.get("location") else ""
        lines.append(f"  - [{status}] {e.get('position_title')} at {e.get('company_name')} ({company_bits}); {when}{where}"
                     + (f"; function/level: {role_bits}" if role_bits else ""))
        if _is_current(e):
            # What the current employer does: its description if it's in the company corpus, else its keywords.
            employer = companies.get(str(e.get("company_id")))
            keywords = [k for k in (e.get("company_categories_and_keywords") or []) if isinstance(k, str)]
            if employer and employer.blurb:
                lines.append(f"      about {employer.name}: {employer.blurb}")
            elif keywords:
                lines.append(f"      {e.get('company_name')} keywords: {', '.join(keywords[:8])}")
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
    skills = [s for s in (r.get("inferred_skills") or []) if isinstance(s, str)]
    if skills:
        lines.append("Skills: " + ", ".join(skills[:15]))
    projects = [p.get("name") for p in (r.get("projects") or [])[:5] if isinstance(p, dict) and p.get("name")]
    if projects:
        lines.append("Projects: " + "; ".join(projects))
    return "\n".join(lines)


def _person_screen_card(r: dict, p: Person) -> str:
    positions = _sorted_positions(r)
    def line(e):
        where = f" ({e['location']})" if e.get("location") else ""
        return f"{e.get('position_title')} at {e.get('company_name')}{where}"
    now = "; ".join(line(e) for e in positions if _is_current(e))
    past = "; ".join(line(e) for e in positions if not _is_current(e))
    parts = [
        f"{p.name} ({p.location})",
        f"headline: {r.get('headline') or ''}",
        f"now: {now[:260]}",
        f"past: {past[:320]}",
        f"education: {'; '.join(p.schools[:3])}",
    ]
    if r.get("summary"):
        parts.append(f"about: {r['summary'][:200]}")
    if r.get("publications"):
        parts.append(f"publications: {len(r['publications'])}")
    return " | ".join(parts)


def annual_revenue_usd(r: dict) -> float | None:
    # revenue_annual is a dict keyed by data source; take the first USD figure.
    for source in (r.get("revenue_annual") or {}).values():
        if isinstance(source, dict) and source.get("annual_revenue_currency") == "USD":
            return source.get("annual_revenue")
    return None


def _rounds(funding: list) -> str:
    parts = []
    for f in funding[-6:]:
        if isinstance(f, dict):
            amount = f.get("amount_raised")
            parts.append(" ".join(str(x) for x in [f.get("type"), f.get("date") or f.get("announced_date"),
                                                   f"${amount:,.0f}" if isinstance(amount, (int, float)) else None] if x))
    return "; ".join(parts) or "none listed"


def _company_card(r: dict, c: Company, max_description_chars: int = 800) -> str:
    revenue = annual_revenue_usd(r)
    funding = r.get("funding_rounds") or []
    keywords = [k for k in (r.get("categories_and_keywords") or []) if isinstance(k, str)]
    competitors = [x.get("company_name") for x in (r.get("competitors") or [])[:8] if isinstance(x, dict)]
    lines = [
        f"Name: {c.name}",
        f"Website: {r.get('website') or r.get('website_domain') or ''}",
        f"Industry: {c.industry}",
        f"Type: {r.get('type') or ''}; ownership: {r.get('ownership_status') or 'unknown'}; public: {r.get('is_public')}; ticker: {r.get('stock_ticker') or 'none'}",
        f"HQ: {r.get('hq_full_address') or r.get('hq_city') or ''}",
        f"Size: {c.size_range}; employees: {c.employees_count}; founded: {c.founded_year}",
        f"Annual revenue (USD): {revenue if revenue is not None else 'unknown'}",
        f"Funding rounds: {len(funding)} ({_rounds(funding)}); B2B: {r.get('is_b2b')}",
        f"Keywords: {', '.join(keywords[:25])}",
        f"Competitors: {', '.join(x for x in competitors if x)}",
        f"Description: {(r.get('description') or '')[:max_description_chars]}",
    ]
    return "\n".join(lines)


def _company_screen_card(r: dict, c: Company) -> str:
    revenue = annual_revenue_usd(r)
    keywords = [k for k in (r.get("categories_and_keywords") or []) if isinstance(k, str)]
    return " | ".join([
        f"{c.name} ({r.get('hq_city') or ''})",
        f"industry: {c.industry}",
        f"type: {r.get('type') or ''}",
        f"size: {c.size_range}, founded {c.founded_year}",
        f"revenue: {f'${revenue:,.0f}' if revenue else 'unknown'}",
        f"keywords: {', '.join(keywords[:12])}",
        f"about: {(r.get('description') or '')[:250]}",
    ])
