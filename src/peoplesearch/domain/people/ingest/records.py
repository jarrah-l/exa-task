"""Raw corpus → normalised records (plain dicts ready for the graph and text stores).

Source quirks handled here, so nothing downstream needs to know about them:
- scalars arrive as strings ("282", "1"); we cast them.
- ``person_company_edges.csv`` only covers the 5k in-corpus companies, so employment edges are built
  from each profile's ``experience`` list instead. Employers outside the company file become *stub*
  company nodes, filled from the company snapshot embedded in each position.
- positions without a ``company_id`` are keyed by normalised name ("n:<name>") so they still join.
- ``active_experience_company_id`` sometimes disagrees with the position flagged active; we trust
  the position flag.
"""

from __future__ import annotations

import io
import json
import math
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from ..normalize import fold, location_tags, norm_company, padded, seniority_from_title


def _int(v: Any) -> int | None:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def _float(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def iter_jsonl(data_dir: Path, prefix: str) -> Iterator[dict[str, Any]]:
    """Yield records from ``<prefix>*.jsonl`` in ``data_dir``, or inside any zip there."""
    files = sorted(data_dir.glob(f"{prefix}*.jsonl"))
    if files:
        for f in files:
            with f.open() as fh:
                yield from (json.loads(line) for line in fh if line.strip())
        return
    for z in sorted(data_dir.glob("*.zip")):
        with zipfile.ZipFile(z) as zf:
            for name in zf.namelist():
                if Path(name).name.startswith(prefix) and name.endswith(".jsonl"):
                    with zf.open(name) as fh:
                        yield from (json.loads(line) for line in io.TextIOWrapper(fh) if line.strip())


def company_key(company_id: Any, name: str | None) -> str | None:
    if company_id not in (None, ""):
        return str(_int(company_id))
    n = norm_company(name or "")
    return f"n:{n}" if n else None


@dataclass
class Corpus:
    people: list[dict] = field(default_factory=list)
    companies: dict[str, dict] = field(default_factory=dict)  # key -> company row (corpus + stubs)
    positions: list[dict] = field(default_factory=list)
    schools: dict[str, dict] = field(default_factory=dict)
    education: list[dict] = field(default_factory=list)
    person_chunks: list[dict] = field(default_factory=list)
    company_docs: list[dict] = field(default_factory=list)


def company_tags(industry: str | None, categories: list[str]) -> list[str]:
    """The folded industry followed by the folded categories, deduplicated, in order.

    One flat label list per company: it is what the ``company_tags`` vocabulary is built from, and what
    a resolved industry concept is matched against. ``categories`` must already be folded.
    """
    return list(dict.fromkeys(t for t in [fold(industry or ""), *categories] if t))


def _company_from_record(c: dict) -> dict:
    revenue = None
    for src in (c.get("revenue_annual") or {}).values():
        if isinstance(src, dict) and src.get("annual_revenue"):
            revenue = max(revenue or 0, float(src["annual_revenue"]))
    rounds = c.get("funding_rounds") or []
    total_funding = sum(r.get("amount_raised") or 0 for r in rounds if (r.get("amount_raised_currency") or "USD") == "USD")
    last_round = (c.get("last_funding_round") or {}).get("type")
    name = c.get("company_name") or ""
    aliases = {norm_company(a) for a in (c.get("company_name_alias") or [])} | {norm_company(name)}
    if c.get("website_domain"):
        aliases.add(norm_company(c["website_domain"].split(".")[0]))
    categories = [fold(k) for k in (c.get("categories_and_keywords") or [])][:40]
    return {
        "key": str(c["company_id"]),
        "name": name,
        "name_norm": norm_company(name),
        "aliases": sorted(a for a in aliases if a),
        "industry": c.get("industry"),
        "industry_norm": padded(c.get("industry") or ""),
        "categories": categories,
        "tags": company_tags(c.get("industry"), categories),
        "size_range": c.get("size_range"),
        "employees": _int(c.get("employees_count")),
        "type": c.get("type"),
        "founded_year": _int(c.get("founded_year")),
        "is_public": c.get("is_public") == "1",
        "total_funding": float(total_funding) if total_funding else None,
        "last_round": last_round,
        "revenue": revenue,
        "hq": c.get("hq_location"),
        "location_norm": location_tags(c.get("hq_city"), c.get("hq_state"), c.get("hq_country")),
        "website": c.get("website"),
        "in_corpus": True,
        "_description": " ".join(filter(None, [c.get("description"), c.get("description_enriched")])),
    }


def _stub_from_position(key: str, e: dict) -> dict:
    name = e.get("company_name") or ""
    categories = [fold(k) for k in (e.get("company_categories_and_keywords") or []) if isinstance(k, str)][:40]
    return {
        "key": key,
        "name": name,
        "name_norm": norm_company(name),
        "aliases": [norm_company(name)] if norm_company(name) else [],
        "industry": e.get("company_industry"),
        "industry_norm": padded(e.get("company_industry") or ""),
        "categories": categories,
        "tags": company_tags(e.get("company_industry"), categories),
        "size_range": e.get("company_size_range"),
        "employees": _int(e.get("company_employees_count")),
        "type": e.get("company_type"),
        "founded_year": _int(e.get("company_founded_year")),
        "is_public": bool(e.get("company_stock_ticker")),
        "total_funding": None,
        "last_round": None,
        "revenue": None,
        "hq": e.get("company_hq_full_address"),
        "location_norm": location_tags(e.get("company_hq_city"), e.get("company_hq_state"), e.get("company_hq_country")),
        "website": e.get("company_website"),
        "in_corpus": False,
        "_description": "",
    }


def _prior(p: dict, n_positions: int) -> float:
    """Query-independent tie-breaker in [0, 1]: network size, profile completeness, history depth.
    Deliberately weak (see ranking.RankWeights); it only orders otherwise-equal candidates."""
    conn = _int(p.get("connections_count")) or 0
    return round(
        0.5 * min(1.0, math.log1p(conn) / math.log1p(500))
        + 0.25 * bool(p.get("summary"))
        + 0.25 * min(1.0, n_positions / 5),
        4,
    )


def load_corpus(data_dir: Path) -> Corpus:
    corpus = Corpus()

    for c in iter_jsonl(data_dir, "companies"):
        row = _company_from_record(c)
        corpus.companies[row["key"]] = row

    # The corpus has some profiles under several person ids with identical content. Keep the first id
    # and record the others on it, so results never show the same person twice but ids still resolve.
    first_id_for_url: dict[str, dict] = {}

    for p in iter_jsonl(data_dir, "people"):
        pid = str(p["id"])
        url = (p.get("linkedin_url") or "").strip().rstrip("/").lower()
        if url and url in first_id_for_url:
            first_id_for_url[url]["duplicate_ids"].append(pid)
            continue
        exp = sorted(p.get("experience") or [], key=lambda e: _int(e.get("order_in_profile")) or 99)
        current = next((e for e in exp if e.get("active_experience") in (1, "1")), None)

        for e in exp:
            key = company_key(e.get("company_id"), e.get("company_name"))
            if not key:
                continue
            company = corpus.companies.get(key)
            if company is None:
                company = corpus.companies[key] = _stub_from_position(key, e)
            elif e.get("company_name") and norm_company(e["company_name"]) not in company["aliases"]:
                company["aliases"].append(norm_company(e["company_name"]))  # name variants seen in profiles
            title = e.get("position_title") or ""
            is_current = e.get("active_experience") in (1, "1")
            pos = {
                "person_id": pid,
                "company_key": key,
                "title": title,
                "title_norm": padded(title),
                "seniority": e.get("management_level") or seniority_from_title(title),
                "function": e.get("department"),
                "from_year": _int(e.get("date_from_year")),
                "to_year": _int(e.get("date_to_year")),
                "is_current": is_current,
                "months": _int(e.get("duration_months")),
                "location": e.get("location"),
            }
            corpus.positions.append(pos)
            if title or e.get("description"):
                span = f"{pos['from_year'] or '?'}–{'present' if is_current else (pos['to_year'] or '?')}"
                industry = f" ({company['industry']})" if company.get("industry") else ""
                corpus.person_chunks.append({
                    "chunk_id": f"{pid}:pos:{len(corpus.positions)}",
                    "entity_id": pid,
                    "kind": "position",
                    "is_current": is_current,
                    "company_key": key,  # lets a role search stay on the employer the graph matched
                    "text": f"{title} at {company['name']}{industry}, {span}. {(e.get('description') or '')[:1200]}".strip(),
                })

        for ed in p.get("education") or []:
            name = ed.get("institution_name")
            if not name:
                continue
            skey = fold(name)
            corpus.schools.setdefault(skey, {"key": skey, "name": name})
            corpus.education.append({
                "person_id": pid,
                "school_key": skey,
                "degree": ed.get("degree"),
                "degree_norm": padded(ed.get("degree") or ""),
                "from_year": _int(ed.get("date_from_year")),
                "to_year": _int(ed.get("date_to_year")),
            })

        title = (current or {}).get("position_title") or p.get("active_experience_title")
        company_name = (current or {}).get("company_name")
        corpus.people.append({
            "id": pid,
            "name": p.get("full_name"),
            "headline": p.get("headline"),
            "title": title,
            "company": company_name,
            "seniority": (current or {}).get("management_level") or p.get("active_experience_management_level")
            or seniority_from_title(title or ""),
            "function": (current or {}).get("department") or p.get("active_experience_department"),
            "location": p.get("location_full"),
            "location_norm": location_tags(p.get("location_full"), *(p.get("location_regions") or [])),
            "linkedin_url": p.get("linkedin_url"),
            "duplicate_ids": [],
            "total_months": _int(p.get("total_experience_duration_months")),
            "prior": _prior(p, len(exp)),
        })
        if url:
            first_id_for_url[url] = corpus.people[-1]
        current_line = f" Currently {title} at {company_name}." if title and company_name else ""
        corpus.person_chunks.append({
            "chunk_id": f"{pid}:profile",
            "entity_id": pid,
            "kind": "profile",
            "is_current": True,  # a profile describes the person as they are now
            "company_key": "",
            "text": f"{p.get('full_name')}. {p.get('headline') or ''}.{current_line} {(p.get('summary') or '')[:1500]}".strip(),
        })

    for c in corpus.companies.values():
        description = c.pop("_description")
        cats = ", ".join(c["categories"][:25])
        text = ". ".join(filter(None, [c["name"], c.get("industry"), cats, description[:1500]]))
        corpus.company_docs.append({
            "chunk_id": c["key"],
            "entity_id": c["key"],
            "name": c["name"],
            "in_corpus": c["in_corpus"],
            "text": text,
        })
    return corpus
