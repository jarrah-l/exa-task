"""Generate synthetic queries over the corpus, with answer sets that are either exact or LLM-labelled.

Two kinds of truth, kept apart on purpose:

  structured  The query only constrains fields that really are structured (current or past employer,
              school), so the answer set is computed exactly by code.
  llm         The query has a semantic part ("product managers", "biotech companies", "senior leaders").
              A string rule would be dumber than the search engine, so instead the generator writes
              the query's criteria plus an exact, structured candidate pool (e.g. "everyone currently
              at Notion", or the whole corpus), and label.py labels that pool with an LLM.

LLM queries are written with relevant_ids = null and truth = "llm_pending". label.py fills them in.
The generator writes about 1.5x the target count of each LLM template, because some will turn out
to have too few (or too many) matches and are dropped after labelling.

Query categories, for slicing results by routing path:
  graph      answerable from employer/school relationships alone
  text       answerable from profile text alone
  hybrid     needs a relationship constraint and a text constraint together
  no_answer  the corpus has no correct result (everyone is in San Francisco)

Usage:
  python generate_synthetic.py --people /path/to/people_sf_5k.jsonl --companies /path/to/companies_sf_5k.jsonl
  python label.py --sets sets/synthetic.jsonl ...     (fills in the llm_pending queries)
"""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from corpus import Company, Person, load_companies, load_people, person_aliases

# Role phrase -> the criterion the judge checks. Plural phrase is used in the query text.
ROLES = {
    "software engineers": "currently works as a software engineer or software developer (any seniority or specialty)",
    "backend engineers": "currently works as a backend / server-side software engineer",
    "engineering managers": "currently manages software engineers (engineering manager, director or head of engineering, VP engineering)",
    "product managers": "currently works in product management (product manager, product lead, head or VP of product)",
    "designers": "currently works as a product, UX, UI, visual or brand designer, or leads a design team",
    "data scientists": "currently works as a data scientist or leads data science",
    "machine learning engineers": "currently works on machine learning or AI as an engineer, researcher or research scientist",
    "recruiters": "currently works in recruiting or talent acquisition",
    "sales leaders": "currently leads a sales team or sales function (head, director, VP or chief of sales or revenue)",
    "account executives": "currently works as an account executive or similar quota-carrying salesperson",
    "founders": "is currently a founder or co-founder of a company",
    "investors": "currently works as an investor (VC, angel, private equity or investment partner)",
    "lawyers": "currently works as a lawyer, attorney or legal counsel",
    "marketing leaders": "currently leads marketing (head, director, VP or chief marketing officer)",
}

SENIORITY = {
    "senior": "is senior in their current role (senior, staff, principal, lead or above)",
    "director-level or above": "is director-level or above in their current role (director, head, VP, C-level, partner)",
}

SENIOR_GROUPS = {
    "senior leaders": "currently holds a senior leadership position (director, head, VP, C-level, partner or founder-CEO)",
    "executives": "currently holds an executive position (VP, C-level, president or managing partner)",
}

# Phrase -> what the judge checks. Deliberately described, not mapped to the vendor's industry labels.
SECTORS = {
    "fintech and financial services": "works in financial services or fintech",
    "venture capital": "is a venture capital or private equity firm",
    "biotech": "works in biotechnology, life sciences or pharma",
    "healthcare": "works in healthcare (providers, health systems, digital health)",
    "higher education": "is a university, college or other higher-education institution",
    "law firms": "is a law firm or legal services provider",
    "nonprofits": "is a nonprofit or charitable organisation",
    "software companies": "builds and sells software",
    "advertising": "is an advertising, marketing or creative agency",
    "real estate": "works in real estate (brokerage, development, property management, proptech)",
    "climate tech": "works on climate, clean energy or sustainability",
    "AI": "builds AI or machine-learning products or models",
    "developer tools": "builds tools or infrastructure for software developers",
    "cybersecurity": "works in cybersecurity",
    "e-commerce": "sells goods online or builds e-commerce technology",
    "gaming": "makes video games or gaming technology",
}

# Short, colloquial company concepts as users type them. Text -> what the judge checks.
SHORT_CONCEPTS = {
    "ai companies": "builds AI or machine-learning products or models as its core business",
    "ai startups": "is a startup whose core product is AI or machine learning",
    "fintech": "builds financial technology (payments, banking, lending, investing or insurance software)",
    "crypto": "works in crypto, blockchain or web3",
    "climate tech": "works on climate, clean energy, decarbonisation or sustainability technology",
    "healthtech": "builds technology for healthcare or health",
    "edtech": "builds technology for education or learning",
    "devtools": "builds tools or infrastructure for software developers",
    "saas companies": "sells software as a subscription service",
    "robotics companies": "builds robots or robotics technology",
    "biotech startups": "is a biotechnology or life-sciences startup",
    "vc firms": "is a venture capital firm",
    "consumer apps": "builds apps or products used directly by consumers",
}

# Vague size words, each pinned to an explicit employee range the pool applies exactly.
VAGUE_SIZES = {"large": (1001, 10**7), "big": (1001, 10**7), "small": (1, 49), "tiny": (1, 10)}

# Colloquial names for some roles, so queries aren't all in the canonical wording.
ROLE_SLANG = {
    "software engineers": ["devs", "SWEs", "engineers", "developers"],
    "product managers": ["PMs", "product people"],
    "machine learning engineers": ["ML engineers", "AI engineers", "ML folks"],
    "account executives": ["AEs", "salespeople"],
    "designers": ["product designers", "UX people"],
    "recruiters": ["talent acquisition folks"],
    "data scientists": ["data people"],
    "lawyers": ["attorneys"],
}

# "Experienced" pinned to a number the judge can check from job dates.
EXPERIENCED_YEARS = 8

SIZE_BANDS = [("small (under 50 people)", 1, 49), ("mid-sized (50 to 500 employees)", 50, 500),
              ("large (over 1000 employees)", 1001, 10**7)]

OFF_GEO_CITIES = ["Berlin", "London", "New York", "Austin", "Toronto", "Singapore", "Paris", "Seattle"]

# Generic employer names that are not real "companies" for the purpose of a query.
NOT_COMPANIES = {"Freelance", "Self-employed", "Stealth Startup", "Stealth", "Self Employed", "Confidential", "Various Companies"}

MIN_TRUTH, MAX_TRUTH = 2, 300
OVERGENERATE = 1.5


def as_companies(phrase: str) -> str:
    """'advertising' -> 'advertising companies', but leave 'law firms' and 'nonprofits' alone."""
    return phrase if phrase.split()[-1] in {"firms", "agencies", "companies", "nonprofits"} else f"{phrase} companies"


class Generator:
    def __init__(self, people: dict[str, Person], companies: dict[str, Company], seed: int):
        self.people = list(people.values())
        self.companies = companies
        self.rng = random.Random(seed)
        self.queries = []
        self.seen_texts = set()

    def _add(self, query: dict) -> bool:
        if query["query"].lower() in self.seen_texts:
            return False
        self.seen_texts.add(query["query"].lower())
        query["query_id"] = f"syn-{len(self.queries) + 1:04d}"
        self.queries.append(query)
        return True

    def exact(self, category, template, text, constraints, relevant, entity_type="person") -> bool:
        if category != "no_answer" and not (MIN_TRUTH <= len(relevant) <= MAX_TRUTH):
            return False
        return self._add({"query": text, "source": "synthetic", "entity_type": entity_type, "category": category,
                          "template": template, "constraints": constraints, "truth": "structured",
                          "relevant_ids": sorted(relevant), "complete": True})

    def pending(self, category, template, text, criteria, pool, entity_type="person") -> bool:
        """pool: {"kind": "all"} or a structured filter label.py resolves exactly, e.g. {"kind": "current_company", "value": "Notion"}."""
        return self._add({"query": text, "source": "synthetic", "entity_type": entity_type, "category": category,
                          "template": template, "constraints": criteria, "criteria": criteria, "pool": pool,
                          "truth": "llm_pending", "relevant_ids": None, "complete": False})

    def count(self, template: str) -> int:
        return sum(q["template"] == template for q in self.queries)

    def target(self, n: int) -> int:
        return round(n * OVERGENERATE)

    def who(self, predicate) -> list[str]:
        return [p.id for p in self.people if predicate(p)]

    def pick(self, options):
        return self.rng.choice(options)

    def sample_dict(self, d: dict, n: int) -> list[tuple]:
        items = list(d.items())
        self.rng.shuffle(items)
        return items[:n]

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

    # ---- structured (exact) templates ----

    def current_company(self, n: int):
        for company in self.sample_names(self.company_counts("current_companies"), n * 2, 3, 120):
            if self.count("current_company") >= n:
                return
            text = self.pick([f"people who work at {company}", f"{company} employees", f"who currently works at {company}?",
                              f"current {company} staff"])
            self.exact("graph", "current_company", text, [f"currently works at {company}"],
                       self.who(lambda p: company in p.current_companies))

    def past_company(self, n: int):
        for company in self.sample_names(self.company_counts("past_companies"), n * 2, 3, 120):
            if self.count("past_company") >= n:
                return
            text = self.pick([f"former {company} employees", f"people who used to work at {company}",
                              f"ex-{company} alumni"])
            self.exact("graph", "past_company", text, [f"previously worked at {company} and does not work there now"],
                       self.who(lambda p: company in p.past_companies))

    def school(self, n: int):
        for school in self.sample_names(self.school_counts(), n * 2, 3, 150):
            if self.count("school") >= n:
                return
            text = self.pick([f"people who studied at {school}", f"{school} alumni", f"graduates of {school}"])
            self.exact("graph", "school", text, [f"attended {school}"], self.who(lambda p: school in p.schools))

    def past_then_current(self, n: int):
        pairs = Counter((a, b) for p in self.people for a in p.past_companies for b in p.current_companies
                        if a not in NOT_COMPANIES and b not in NOT_COMPANIES)
        # "Docusign" then "DocuSign" is one company spelled two ways, not a move.
        candidates = sorted(pair for pair, c in pairs.items() if c >= 2 and pair[0].lower() != pair[1].lower())
        self.rng.shuffle(candidates)
        for past, now in candidates[:n * 2]:
            if self.count("past_then_current") >= n:
                return
            text = self.pick([f"former {past} employees now at {now}", f"people at {now} who previously worked at {past}",
                              f"ex-{past} people working at {now}"])
            self.exact("graph", "past_then_current", text, [f"previously worked at {past}", f"currently works at {now}"],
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
            self.exact("graph", "coworkers_of", text, [f"currently works at {company}", f"is not {anchor.name}"],
                       self.who(lambda p: company in p.current_companies and p.id != anchor.id))

    def company_employs_alumni_of(self, n: int):
        """Companies (in corpus) where at least one current employee used to work at X."""
        for past in self.sample_names(self.company_counts("past_companies"), n * 4, 5, 200):
            if self.count("company_employs_alumni_of") >= n:
                return
            ids = {cid for p in self.people if past in p.past_companies for cid in p.current_company_ids
                   if cid in self.companies and self.companies[cid].name != past}
            text = self.pick([f"companies that hired former {past} employees", f"companies with ex-{past} people on staff"])
            self.exact("graph", "company_employs_alumni_of", text,
                       [f"at least one current employee previously worked at {past}"], sorted(ids), entity_type="company")

    # ---- LLM-labelled people templates ----

    def role(self, n: int):
        for role, criterion in self.sample_dict(ROLES, self.target(n)):
            self.pending("text", "role", self.pick([role, f"{role} in San Francisco", f"find {role}"]),
                         [criterion], {"kind": "all"})

    def role_seniority(self, n: int):
        # Roles that already imply a level ("sales leaders", "founders") make redundant queries.
        plain = {r: c for r, c in ROLES.items() if not r.endswith(("leaders", "managers")) and r not in ("founders", "investors")}
        for role, criterion in self.sample_dict(plain, self.target(n)):
            level, level_criterion = self.pick(list(SENIORITY.items()))
            self.pending("text", "role_seniority", f"{level} {role}", [criterion, level_criterion], {"kind": "all"})

    def role_at_company(self, n: int):
        companies = self.sample_names(self.company_counts("current_companies"), self.target(n), 8, 120)
        for company in companies:
            role, criterion = self.sample_dict(ROLES, 1)[0]
            text = self.pick([f"{role} at {company}", f"{company} {role}", f"{role} who work at {company}"])
            self.pending("hybrid", "role_at_company", text, [f"currently works at {company}", criterion],
                         {"kind": "current_company", "value": company})

    def role_from_school(self, n: int):
        for school in self.sample_names(self.school_counts(), self.target(n), 20, 400):
            role, criterion = self.sample_dict(ROLES, 1)[0]
            text = self.pick([f"{role} who went to {school}", f"{school} alumni working as {role}"])
            self.pending("hybrid", "role_from_school", text, [f"attended {school}", criterion],
                         {"kind": "school", "value": school})

    def role_ex_company(self, n: int):
        for company in self.sample_names(self.company_counts("past_companies"), self.target(n), 20, 200):
            role, criterion = self.sample_dict(ROLES, 1)[0]
            text = self.pick([f"{role} who used to work at {company}", f"ex-{company} {role}"])
            self.pending("hybrid", "role_ex_company", text, [f"previously worked at {company}", criterion],
                         {"kind": "past_company", "value": company})

    def role_in_sector(self, n: int):
        for _ in range(self.target(n)):
            role, criterion = self.sample_dict(ROLES, 1)[0]
            sector, sector_criterion = self.sample_dict(SECTORS, 1)[0]
            self.pending("hybrid", "role_in_sector", f"{role} in {sector}",
                         [criterion, f"their current employer {sector_criterion}"], {"kind": "all"})

    def seniority_in_sector(self, n: int):
        for _ in range(self.target(n)):
            label, criterion = self.pick(list(SENIOR_GROUPS.items()))
            sector, sector_criterion = self.sample_dict(SECTORS, 1)[0]
            self.pending("hybrid", "seniority_in_sector", f"{label} in {sector}",
                         [criterion, f"their current employer {sector_criterion}"], {"kind": "all"})

    def role_experienced(self, n: int):
        """Vague qualifier + colloquial role, e.g. "experienced devs"."""
        for role, criterion in self.sample_dict(ROLES, self.target(n)):
            name = self.pick(ROLE_SLANG.get(role, [role]))
            word = self.pick(["experienced", "seasoned", "veteran"])
            self.pending("text", "role_experienced", f"{word} {name}",
                         [criterion, f"has at least {EXPERIENCED_YEARS} years of professional experience in this line of "
                                     f"work, counting from the job dates on the record"], {"kind": "all"})

    # ---- LLM-labelled company templates ----

    def company_concept(self, n: int):
        """Short, bare concepts as users type them: "fintech", "ai companies", "crypto"."""
        for text, criterion in self.sample_dict(SHORT_CONCEPTS, self.target(n)):
            self.pending("text", "company_concept", text, [f"the company {criterion}"], {"kind": "all"}, "company")

    def company_vague_size(self, n: int):
        """Vague size word + short concept, e.g. "large fintech". The size word is pinned to a range."""
        for _ in range(self.target(n)):
            concept, criterion = self.sample_dict(SHORT_CONCEPTS, 1)[0]
            word, (lo, hi) = self.pick(list(VAGUE_SIZES.items()))
            noun = concept if concept.split()[-1] in {"companies", "startups", "firms", "apps"} else f"{concept} companies"
            self.pending("text", "company_vague_size", f"{word} {noun}",
                         [f"the company {criterion}", f"has {lo}-{hi} employees"],
                         {"kind": "employees", "min": lo, "max": hi}, "company")

    def company_sector(self, n: int):
        for sector, criterion in self.sample_dict(SECTORS, self.target(n)):
            text = self.pick([as_companies(sector), f"{as_companies(sector)} in San Francisco", f"find {as_companies(sector)}"])
            self.pending("text", "company_sector", text, [f"the company {criterion}"], {"kind": "all"}, "company")

    def company_sector_size(self, n: int):
        for _ in range(self.target(n)):
            sector, criterion = self.sample_dict(SECTORS, 1)[0]
            size_label, lo, hi = self.pick(SIZE_BANDS)
            # Employee count is a structured field, so it bounds the pool exactly; the sector is judged.
            self.pending("text", "company_sector_size", f"{size_label} {as_companies(sector)}",
                         [f"the company {criterion}", f"has {lo}-{hi} employees"],
                         {"kind": "employees", "min": lo, "max": hi}, "company")

    def company_sector_founded(self, n: int):
        for _ in range(self.target(n)):
            sector, criterion = self.sample_dict(SECTORS, 1)[0]
            year = self.pick([2010, 2015, 2018, 2020, 2022])
            text = self.pick([f"{as_companies(sector)} founded after {year}", f"{as_companies(sector)} started since {year}"])
            self.pending("text", "company_sector_founded", text, [f"the company {criterion}", f"founded after {year}"],
                         {"kind": "founded_after", "year": year}, "company")

    # ---- no-answer templates ----

    def off_geo(self, n: int):
        companies = self.sample_names(self.company_counts("current_companies"), 50, 5, 120)
        for _ in range(n * 3):
            if self.count("off_geo") >= n:
                return
            city = self.pick(OFF_GEO_CITIES)
            role = self.pick(list(ROLES))
            text = self.pick([f"{role} in {city}", f"{role} based in {city}", f"people at {self.pick(companies)} in {city}"])
            self.exact("no_answer", "off_geo", text, [f"located in {city} (nobody in the corpus is)"], [])

    def company_off_geo(self, n: int):
        for _ in range(n * 3):
            if self.count("company_off_geo") >= n:
                return
            sector = self.pick(list(SECTORS))
            city = self.pick(OFF_GEO_CITIES)
            text = self.pick([f"{as_companies(sector)} headquartered in {city}", f"{as_companies(sector)} in {city}"])
            self.exact("no_answer", "company_off_geo", text, [f"headquartered in {city} (no company in the corpus is)"], [],
                       entity_type="company")


# Target number of queries per LLM template after labelling; label.py trims to these.
LLM_TARGETS = {"role": 10, "role_seniority": 10, "role_at_company": 20, "role_from_school": 15, "role_ex_company": 15,
               "role_in_sector": 15, "seniority_in_sector": 10, "company_sector": 12, "company_sector_size": 12,
               "company_sector_founded": 12, "role_experienced": 10, "company_concept": 12,
               "company_vague_size": 10}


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
    g.company_employs_alumni_of(15)
    for template, n in LLM_TARGETS.items():
        getattr(g, template)(n)
    g.off_geo(20)
    g.company_off_geo(10)
    for q in g.queries:
        q["target_count"] = LLM_TARGETS.get(q["template"])

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for q in g.queries:
            f.write(json.dumps(q) + "\n")

    # The scorer maps duplicate person ids returned by the service onto the canonical ids used here.
    aliases = person_aliases(args.people)
    with open(out.parent / "person_aliases.json", "w") as f:
        json.dump(aliases, f, indent=0, sort_keys=True)

    by_template = Counter((q["template"], q["truth"]) for q in g.queries)
    print(f"wrote {len(g.queries)} queries to {out} ({len(aliases)} duplicate person ids in person_aliases.json)")
    for (template, truth), count in sorted(by_template.items(), key=lambda x: (x[0][1], x[0][0])):
        print(f"  {template:26s} {truth:12s} {count:3d}")


if __name__ == "__main__":
    main()
