"""Generate natural-language queries whose complete answer sets we can compute exactly from the corpus.

Each query comes from a template over structured fields (current/past employer, school,
role family, seniority, industry). Because truth is computed by code, recall@K is exact,
up to how well the role-family regexes capture "what a person means" by a job title.

Queries target either people or companies (entity_type); a result is graded on the ID of
that entity type only.

Query categories, for slicing results by routing path:
  graph      answerable from employer/school relationships alone
  text       answerable from titles/profile text alone
  hybrid     needs a relationship constraint and a text constraint together
  no_answer  the corpus has no correct result (everyone is in San Francisco)

Usage:
  python generate_synthetic.py --people /path/to/people_sf_5k.jsonl --companies /path/to/companies_sf_5k.jsonl
"""

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

from corpus import Company, Person, load_companies, load_people, matches_any, person_aliases

# Role families: what someone typing the phrase plausibly means, matched against current titles.
# These are the main source of label noise in the synthetic set, so keep them conservative.
ROLE_FAMILIES = {
    "software engineers": r"\b(software|backend|back-end|frontend|front-end|full[- ]?stack|platform|infrastructure|mobile|ios|android|site reliability|devops|embedded|machine learning|ml)\s+(engineer|developer)\b|member of technical staff|\bswe\b",
    "backend engineers": r"\b(backend|back-end|back end|server)\b.*\b(engineer|developer)\b",
    "engineering managers": r"\bengineering manager\b|\bmanager,? (software )?engineering\b|\bdirector,? (of )?(software )?engineering\b|\bhead of engineering\b|\bvp,? (of )?engineering\b",
    "product managers": r"\bproduct manager\b|\bproduct lead\b|\bhead of product\b|\bproduct director\b|\bdirector,? (of )?product( management)?$|\bvp,? (of )?product\b",
    "designers": r"\b(product|ux|ui|visual|graphic|interaction|brand|motion)\s*(/\s*\w+\s*)?designer\b|\bproduct design\b|\bdesign lead\b|\bhead of design\b",
    "data scientists": r"\bdata scientist\b|\bhead of data science\b|\bdirector,? (of )?data science\b",
    "machine learning engineers": r"\b(machine learning|ml|ai)\s+(engineer|researcher|scientist)\b|\bresearch (scientist|engineer)\b",
    "recruiters": r"\brecruit(er|ing)\b|\btalent acquisition\b|\bsourcer\b",
    "account executives": r"\baccount executive\b",
    "founders": r"\b(co-?)?founder\b",
    "investors": r"\b(venture|investment) partner\b|\bgeneral partner\b|\binvestor\b|\bprincipal\b.*\b(capital|ventures)\b|\bventure capitalist\b",
    "lawyers": r"\battorney\b|\blawyer\b|\bcounsel\b|\bchief legal officer\b|\blaw clerk\b",
    "marketing leaders": r"\b(head|director|vp|vice president|chief)\b.*\bmarketing\b|\bcmo\b",
}

SENIORITY = {
    "senior leaders": {"Director", "Head", "President/Vice President", "Vice President", "C-Level"},
    "executives": {"C-Level", "President/Vice President", "Vice President"},
}

INDUSTRY_PHRASES = {
    "fintech and financial services": {"Financial Services"},
    "venture capital": {"Venture Capital and Private Equity Principals"},
    "biotech": {"Biotechnology Research", "Pharmaceutical Manufacturing"},
    "healthcare": {"Hospitals and Health Care"},
    "higher education": {"Higher Education"},
    "law firms": {"Law Practice", "Legal Services"},
    "nonprofits": {"Non-profit Organizations"},
    "software companies": {"Software Development"},
}

COMPANY_INDUSTRIES = {
    **INDUSTRY_PHRASES,
    "advertising": {"Advertising Services"},
    "real estate": {"Real Estate"},
    "architecture": {"Architecture and Planning"},
    "IT consulting": {"IT Services and IT Consulting"},
    "fitness and wellness": {"Wellness and Fitness Services"},
    "hospitality": {"Hospitality"},
    "design agencies": {"Design Services"},
    "management consulting": {"Business Consulting and Services"},
}

def as_companies(phrase: str) -> str:
    """'advertising' -> 'advertising companies', but leave 'law firms' and 'nonprofits' alone."""
    return phrase if phrase.split()[-1] in {"firms", "agencies", "companies", "nonprofits"} else f"{phrase} companies"


SIZE_BANDS = [("small (under 50 people)", 1, 50), ("mid-sized (50 to 500 employees)", 50, 500),
              ("large (over 1000 employees)", 1000, 10**7)]

OFF_GEO_CITIES = ["Berlin", "London", "New York", "Austin", "Toronto", "Singapore", "Paris", "Seattle"]

# Generic employer names that are not real "companies" for the purpose of a query.
NOT_COMPANIES = {"Freelance", "Self-employed", "Stealth Startup", "Stealth", "Self Employed", "Confidential", "Various Companies"}

MIN_TRUTH, MAX_TRUTH = 2, 300


class Generator:
    def __init__(self, people: dict[str, Person], companies: dict[str, Company], seed: int):
        self.people = list(people.values())
        self.companies = companies
        self.rng = random.Random(seed)
        self.queries = []
        self.seen_texts = set()

    def add(self, category: str, template: str, text: str, constraints: list[str], relevant: list[str],
            entity_type: str = "person"):
        if text.lower() in self.seen_texts:
            return False
        if category != "no_answer" and not (MIN_TRUTH <= len(relevant) <= MAX_TRUTH):
            return False
        self.seen_texts.add(text.lower())
        self.queries.append({
            "query_id": f"syn-{len(self.queries) + 1:04d}",
            "query": text,
            "source": "synthetic",
            "entity_type": entity_type,
            "category": category,
            "template": template,
            "constraints": constraints,
            "relevant_ids": sorted(relevant),
            "complete": True,
        })
        return True

    def count(self, template: str) -> int:
        return sum(q["template"] == template for q in self.queries)

    def who(self, predicate) -> list[str]:
        return [p.id for p in self.people if predicate(p)]

    def pick(self, options):
        return self.rng.choice(options)

    # ---- frequency tables used to choose template parameters ----

    def company_counts(self, attr: str) -> Counter:
        return Counter(c for p in self.people for c in getattr(p, attr) if c not in NOT_COMPANIES)

    def school_counts(self) -> Counter:
        return Counter(s for p in self.people for s in p.schools)

    def sample_names(self, counts: Counter, n: int, lo: int, hi: int) -> list[str]:
        """Sample names without replacement, weighted by sqrt(frequency).

        Uniform sampling would be almost all tiny companies; weighting by frequency would be
        all Salesforce and Google. sqrt is a middle ground closer to what users ask about.
        """
        names = sorted(name for name, c in counts.items() if lo <= c <= hi)
        keyed = [(self.rng.random() ** (1 / counts[name] ** 0.5), name) for name in names]
        return [name for _, name in sorted(keyed, reverse=True)[:n]]

    # ---- graph templates ----

    def current_company(self, n: int):
        for company in self.sample_names(self.company_counts("current_companies"), n * 2, 3, 120):
            if self.count("current_company") >= n:
                return
            text = self.pick([f"people who work at {company}", f"{company} employees", f"who currently works at {company}?",
                              f"current {company} staff"])
            self.add("graph", "current_company", text, [f"currently works at {company}"],
                     self.who(lambda p: company in p.current_companies))

    def past_company(self, n: int):
        for company in self.sample_names(self.company_counts("past_companies"), n * 2, 3, 120):
            if self.count("past_company") >= n:
                return
            text = self.pick([f"former {company} employees", f"people who used to work at {company}",
                              f"ex-{company} alumni"])
            self.add("graph", "past_company", text, [f"previously worked at {company} and does not work there now"],
                     self.who(lambda p: company in p.past_companies))

    def school(self, n: int):
        for school in self.sample_names(self.school_counts(), n * 2, 3, 150):
            if self.count("school") >= n:
                return
            text = self.pick([f"people who studied at {school}", f"{school} alumni", f"graduates of {school}"])
            self.add("graph", "school", text, [f"attended {school}"], self.who(lambda p: school in p.schools))

    def past_then_current(self, n: int):
        pairs = Counter((a, b) for p in self.people for a in p.past_companies for b in p.current_companies
                        if a not in NOT_COMPANIES and b not in NOT_COMPANIES)
        candidates = [pair for pair, c in pairs.items() if c >= 2]
        self.rng.shuffle(candidates)
        for past, now in candidates[:n * 2]:
            if self.count("past_then_current") >= n:
                return
            text = self.pick([f"former {past} employees now at {now}", f"people at {now} who previously worked at {past}",
                              f"ex-{past} people working at {now}"])
            self.add("graph", "past_then_current", text, [f"previously worked at {past}", f"currently works at {now}"],
                     self.who(lambda p: past in p.past_companies and now in p.current_companies))

    def coworkers_of(self, n: int):
        current_counts = self.company_counts("current_companies")
        anchors = [p for p in self.people if p.name and any(3 <= current_counts[c] <= 60 for c in p.current_companies)]
        self.rng.shuffle(anchors)
        for anchor in anchors[:n * 2]:
            if self.count("coworkers_of") >= n:
                return
            company = next(c for c in anchor.current_companies if 3 <= current_counts[c] <= 60)
            text = self.pick([f"people who work with {anchor.name} at {company}", f"{anchor.name}'s colleagues at {company}"])
            self.add("graph", "coworkers_of", text, [f"currently works at {company}", f"is not {anchor.name}"],
                     self.who(lambda p: company in p.current_companies and p.id != anchor.id))

    # ---- text templates ----

    def role(self, n: int):
        for role, pattern in self.sample_dict(ROLE_FAMILIES, n):
            self.add("text", "role", self.pick([role, f"{role} in San Francisco", f"find {role}"]),
                     [f"current title is a kind of {role[:-1]}"], self.who(lambda p: matches_any(pattern, p.current_titles)))

    def role_seniority(self, n: int):
        for role, pattern in self.sample_dict(ROLE_FAMILIES, n):
            level = self.pick(["senior", "director-level or above"])
            if level == "senior":
                ok = lambda p: matches_any(pattern, p.current_titles) and matches_any(r"\b(senior|sr\.?|staff|principal|lead)\b", p.current_titles)
            else:
                ok = lambda p: matches_any(pattern, p.current_titles) and p.management_level in SENIORITY["senior leaders"]
            self.add("text", "role_seniority", f"{level} {role}", [f"current title is a kind of {role[:-1]}", f"is {level}"],
                     self.who(ok))

    # ---- hybrid templates ----

    def role_at_company(self, n: int):
        added = 0
        companies = self.sample_names(self.company_counts("current_companies"), 200, 5, 120)
        for company in companies:
            for role, pattern in self.sample_dict(ROLE_FAMILIES, 3):
                text = self.pick([f"{role} at {company}", f"{company} {role}", f"{role} who work at {company}"])
                if self.add("hybrid", "role_at_company", text, [f"currently works at {company}", f"current title is a kind of {role[:-1]}"],
                            self.who(lambda p: company in p.current_companies and matches_any(pattern, p.current_titles))):
                    added += 1
                if added >= n:
                    return

    def role_from_school(self, n: int):
        added = 0
        for school in self.sample_names(self.school_counts(), 200, 20, 400):
            role, pattern = self.sample_dict(ROLE_FAMILIES, 1)[0]
            text = self.pick([f"{role} who went to {school}", f"{school} alumni working as {role}"])
            if self.add("hybrid", "role_from_school", text, [f"attended {school}", f"current title is a kind of {role[:-1]}"],
                        self.who(lambda p: school in p.schools and matches_any(pattern, p.current_titles))):
                added += 1
            if added >= n:
                return

    def role_ex_company(self, n: int):
        added = 0
        for company in self.sample_names(self.company_counts("past_companies"), 200, 20, 200):
            role, pattern = self.sample_dict(ROLE_FAMILIES, 1)[0]
            text = self.pick([f"{role} who used to work at {company}", f"ex-{company} {role}"])
            if self.add("hybrid", "role_ex_company", text, [f"previously worked at {company}", f"current title is a kind of {role[:-1]}"],
                        self.who(lambda p: company in p.past_companies and matches_any(pattern, p.current_titles))):
                added += 1
            if added >= n:
                return

    def role_in_industry(self, n: int):
        for _ in range(n * 3):
            role, pattern = self.sample_dict(ROLE_FAMILIES, 1)[0]
            phrase, industries = self.sample_dict(INDUSTRY_PHRASES, 1)[0]
            self.add("hybrid", "role_in_industry", f"{role} in {phrase}",
                     [f"current employer's industry is {phrase}", f"current title is a kind of {role[:-1]}"],
                     self.who(lambda p: matches_any(pattern, p.current_titles) and set(p.current_industries) & industries))
            if self.count("role_in_industry") >= n:
                return

    def seniority_in_industry(self, n: int):
        for _ in range(n * 3):
            label, levels = self.sample_dict(SENIORITY, 1)[0]
            phrase, industries = self.sample_dict(INDUSTRY_PHRASES, 1)[0]
            self.add("hybrid", "seniority_in_industry", f"{label} in {phrase}",
                     [f"current employer's industry is {phrase}", f"management level is one of {sorted(levels)}"],
                     self.who(lambda p: p.management_level in levels and set(p.current_industries) & industries))
            if self.count("seniority_in_industry") >= n:
                return

    # ---- no-answer templates ----

    def off_geo(self, n: int):
        companies = self.sample_names(self.company_counts("current_companies"), 50, 5, 120)
        for _ in range(n * 3):
            city = self.pick(OFF_GEO_CITIES)
            role = self.pick(list(ROLE_FAMILIES))
            text = self.pick([f"{role} in {city}", f"{role} based in {city}", f"people at {self.pick(companies)} in {city}"])
            self.add("no_answer", "off_geo", text, [f"located in {city} (nobody in the corpus is)"], [])
            if sum(q["category"] == "no_answer" for q in self.queries) >= n:
                return

    # ---- company templates ----

    def companies_where(self, predicate) -> list[str]:
        return [c.id for c in self.companies.values() if predicate(c)]

    def add_company(self, category, template, text, constraints, relevant):
        return self.add(category, template, text, constraints, relevant, entity_type="company")

    def company_industry(self, n: int):
        for phrase, industries in self.sample_dict(COMPANY_INDUSTRIES, n):
            text = self.pick([as_companies(phrase), f"{as_companies(phrase)} in San Francisco", f"find {as_companies(phrase)}"])
            self.add_company("text", "company_industry", text, [f"industry is {phrase}"],
                             self.companies_where(lambda c: c.industry in industries))

    def company_industry_size(self, n: int):
        for _ in range(n * 4):
            phrase, industries = self.sample_dict(COMPANY_INDUSTRIES, 1)[0]
            size_label, lo, hi = self.pick(SIZE_BANDS)
            self.add_company("text", "company_industry_size", f"{size_label} {as_companies(phrase)}",
                             [f"industry is {phrase}", f"has {lo}-{hi} employees"],
                             self.companies_where(lambda c: c.industry in industries and c.employees_count is not None
                                                  and lo <= c.employees_count <= hi))
            if self.count("company_industry_size") >= n:
                return

    def company_industry_founded(self, n: int):
        for _ in range(n * 4):
            phrase, industries = self.sample_dict(COMPANY_INDUSTRIES, 1)[0]
            year = self.pick([2010, 2015, 2018, 2020, 2022])
            text = self.pick([f"{as_companies(phrase)} founded after {year}", f"{as_companies(phrase)} started since {year}"])
            self.add_company("text", "company_industry_founded", text, [f"industry is {phrase}", f"founded after {year}"],
                             self.companies_where(lambda c: c.industry in industries and (c.founded_year or 0) > year))
            if self.count("company_industry_founded") >= n:
                return

    def company_keyword(self, n: int):
        counts = Counter(k.lower() for c in self.companies.values() for k in set(c.keywords))
        keywords = [k for k in self.sample_names(counts, n * 4, 8, 150) if 4 <= len(k) <= 30]
        for kw in keywords:
            if self.count("company_keyword") >= n:
                return
            text = self.pick([f"companies working on {kw}", f"{kw} companies", f"startups doing {kw}"])
            self.add_company("text", "company_keyword", text, [f"is tagged with the keyword '{kw}'"],
                             self.companies_where(lambda c: kw in (k.lower() for k in c.keywords)))

    def company_employs_alumni_of(self, n: int):
        """Companies (in corpus) where at least one current employee used to work at X."""
        past_counts = self.company_counts("past_companies")
        for past in self.sample_names(past_counts, n * 4, 5, 200):
            if self.count("company_employs_alumni_of") >= n:
                return
            ids = {cid for p in self.people if past in p.past_companies for cid in p.current_company_ids
                   if cid in self.companies and self.companies[cid].name != past}
            text = self.pick([f"companies that hired former {past} employees", f"companies with ex-{past} people on staff"])
            self.add_company("graph", "company_employs_alumni_of", text,
                             [f"at least one current employee previously worked at {past}"], sorted(ids))

    def company_founded_by_alumni_of(self, n: int):
        """Companies (in corpus) with a current founder who attended school X."""
        founders = [p for p in self.people if matches_any(ROLE_FAMILIES["founders"], p.current_titles)]
        school_counts = Counter(s for p in founders for s in p.schools)
        for school in self.sample_names(school_counts, n * 4, 3, 200):
            if self.count("company_founded_by_alumni_of") >= n:
                return
            ids = set()
            for p in founders:
                if school not in p.schools:
                    continue
                # Only the companies where the person's title is the founder title, not every current role.
                for e in p.raw.get("experience") or []:
                    cid = str(e.get("company_id"))
                    if (str(e.get("active_experience")) == "1" and cid in self.companies
                            and matches_any(ROLE_FAMILIES["founders"], [e.get("position_title") or ""])):
                        ids.add(cid)
            text = self.pick([f"companies founded by {school} alumni", f"startups started by {school} graduates"])
            self.add_company("hybrid", "company_founded_by_alumni_of", text,
                             [f"a current founder attended {school}"], sorted(ids))

    def company_off_geo(self, n: int):
        for _ in range(n * 3):
            phrase = self.pick(list(COMPANY_INDUSTRIES))
            city = self.pick(OFF_GEO_CITIES)
            text = self.pick([f"{as_companies(phrase)} headquartered in {city}", f"{as_companies(phrase)} in {city}"])
            self.add_company("no_answer", "company_off_geo", text, [f"headquartered in {city} (no company in the corpus is)"], [])
            if self.count("company_off_geo") >= n:
                return

    def sample_dict(self, d: dict, n: int) -> list[tuple]:
        items = list(d.items())
        self.rng.shuffle(items)
        return items[:n]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--people", required=True, help="path to people_sf_5k.jsonl")
    parser.add_argument("--companies", required=True, help="path to companies_sf_5k.jsonl")
    parser.add_argument("--out", default=str(Path(__file__).parent / "sets" / "synthetic.jsonl"))
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    g = Generator(load_people(args.people), load_companies(args.companies), args.seed)
    g.current_company(20)
    g.past_company(15)
    g.school(15)
    g.past_then_current(15)
    g.coworkers_of(10)
    g.role(12)
    g.role_seniority(12)
    g.role_at_company(20)
    g.role_from_school(15)
    g.role_ex_company(15)
    g.role_in_industry(15)
    g.seniority_in_industry(10)
    g.off_geo(20)
    g.company_industry(10)
    g.company_industry_size(12)
    g.company_industry_founded(12)
    g.company_keyword(20)
    g.company_employs_alumni_of(15)
    g.company_founded_by_alumni_of(12)
    g.company_off_geo(10)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for q in g.queries:
            f.write(json.dumps(q) + "\n")

    # The scorer maps duplicate person ids returned by the service onto the canonical ids used here.
    aliases = person_aliases(args.people)
    with open(out.parent / "person_aliases.json", "w") as f:
        json.dump(aliases, f, indent=0, sort_keys=True)
    print(f"wrote {len(aliases)} duplicate person ids to {out.parent / 'person_aliases.json'}")

    by_template = Counter(q["template"] for q in g.queries)
    by_type = Counter(q["entity_type"] for q in g.queries)
    print(f"{by_type['person']} people queries, {by_type['company']} company queries")
    print(f"wrote {len(g.queries)} queries to {out}")
    for template, count in sorted(by_template.items()):
        sizes = [len(q["relevant_ids"]) for q in g.queries if q["template"] == template]
        print(f"  {template:24s} {count:3d} queries, answer-set size {min(sizes)}-{max(sizes)}")


if __name__ == "__main__":
    main()
