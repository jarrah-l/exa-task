"""Generate multi-hop graph queries whose truth is computed exactly from the raw corpus.

Every query here needs at least two relationship hops beyond the result entity (e.g. person ->
employer -> founder -> past employer). Truth uses only structured fields of the raw dataset
(employer identity, current/past flag, school, and the source's own ``management_level``), never an
LLM and never the search engine's databases, so it can't inherit a pipeline bug.

Role predicates are crisp and defined on structured data:
- founder of C: a position at C whose management_level is "Founder" or whose title names the
  person a founder ("Co-founder & CEO" is filed as C-Level in the source data).
- C-level executive: a current position with management_level "C-Level".

Usage: python evals/multihop/generate.py DATA_DIR [--out evals/multihop/multihop.jsonl]
"""

import argparse
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

TRAIN_SHARE = 0.3  # same frozen 30/70 convention as evals/splits.py
PER_TEMPLATE = 20
MIN_TRUTH, MAX_TRUTH = 3, 150
# Employers left out as the "ex-X" company: renamed companies, whose old and new names the engine may
# legitimately treat as one (so exact name-based truth would be wrong), and schools, which read oddly as
# employers and collide with the school hop ("went to Cambridge and used to work at Cambridge").
RENAMED = {"facebook", "meta", "twitter", "x"}
EDUCATION = re.compile(r"education|e-?learning", re.I)
FOUNDER_TITLE = re.compile(r"\bfounder\b|\bco-?founder\b|\bcofounder\b", re.I)


def fold(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def load(data_dir: Path):
    companies = {}
    for line in open(data_dir / "companies_sf_5k.jsonl"):
        r = json.loads(line)
        companies[str(r.get("cs_company_id") or r["company_id"])] = r.get("company_name") or ""
    people, seen = {}, set()
    for line in open(data_dir / "people_sf_5k.jsonl"):
        r = json.loads(line)
        url = (r.get("linkedin_url") or "").strip().rstrip("/").lower()
        if url and url in seen:  # duplicate profile: keep the first id, like ingest and evals do
            continue
        seen.add(url)
        jobs = []
        for e in r.get("experience") or []:
            if not e.get("company_id"):
                continue
            jobs.append({
                "cid": str(e["company_id"]), "cname": fold(e.get("company_name")),
                "display": e.get("company_name") or "",
                "industry": e.get("company_industry") or "",
                "current": str(e.get("active_experience")) == "1",
                "level": e.get("management_level"),
                "founder": e.get("management_level") == "Founder" or bool(FOUNDER_TITLE.search(e.get("position_title") or "")),
            })
        schools = {fold(ed.get("institution_name")): ed.get("institution_name")
                   for ed in r.get("education") or [] if fold(ed.get("institution_name"))}
        people[str(r["id"])] = {"jobs": jobs, "schools": schools, "name": r.get("full_name") or ""}
    return people, companies


class Truth:
    """Indexes over the corpus that make each hop a set operation."""

    def __init__(self, people, companies):
        self.people, self.companies = people, companies
        self.current_staff = defaultdict(set)  # company id -> people currently there
        self.founders = defaultdict(set)  # company id -> people who founded it (founder position, any time)
        self.ex = defaultdict(set)  # folded company name -> people who worked there and no longer do
        self.alumni = defaultdict(set)  # folded school -> people
        self.display = {}
        self.schoolish = set()  # employer names filed under an education industry
        for pid, p in people.items():
            current_names = {j["cname"] for j in p["jobs"] if j["current"]}
            for j in p["jobs"]:
                self.display.setdefault(j["cname"], j["display"])
                if EDUCATION.search(j["industry"]):
                    self.schoolish.add(j["cname"])
                if j["current"]:
                    self.current_staff[j["cid"]].add(pid)
                elif j["cname"] not in current_names:
                    self.ex[j["cname"]].add(pid)
                if j["founder"]:
                    self.founders[j["cid"]].add(pid)
            for s in p["schools"]:
                self.alumni[s].add(pid)
                self.display.setdefault("school:" + s, p["schools"][s])

    def companies_founded_by(self, founders: set[str]) -> set[str]:
        return {cid for cid, fs in self.founders.items() if fs & founders}

    def companies_founded_by_ex(self, name: str) -> set[str]:
        # The founded company is not the alumni company itself.
        return {cid for cid in self.companies_founded_by(self.ex[name]) if fold(self.cname(cid)) != name}

    def cname(self, cid: str) -> str:
        return self.companies.get(cid) or next(
            (j["display"] for p in self.people.values() for j in p["jobs"] if j["cid"] == cid), "")

    def employees(self, cids: set[str], level: str | None = None) -> set[str]:
        out = set()
        for pid, p in self.people.items():
            if any(j["current"] and j["cid"] in cids and (level is None or j["level"] == level) for j in p["jobs"]):
                out.add(pid)
        return out

    def companies_with_staff(self, pred) -> set[str]:
        """In-corpus companies with a current employee whose job there and profile satisfy pred(pid, job)."""
        out = set()
        for pid, p in self.people.items():
            for j in p["jobs"]:
                if j["current"] and j["cid"] in self.companies and pred(pid, j):
                    out.add(j["cid"])
        return out


def build(t: Truth, rng: random.Random):
    rows = []

    def add(template, entity_type, text, relevant, hops, constraints):
        rows.append({"query": text, "source": "multihop", "entity_type": entity_type, "category": "multihop",
                     "template": template, "hops": hops, "constraints": constraints,
                     "relevant_ids": sorted(relevant), "truth": "structured", "complete": True})

    def ok(s):
        return MIN_TRUTH <= len(s) <= MAX_TRUTH

    ex_names = sorted(n for n, ps in t.ex.items() if len(ps) >= 5 and n and n not in RENAMED and n not in t.schoolish)
    rng.shuffle(ex_names)
    schools = sorted(s for s, ps in t.alumni.items() if len(ps) >= 5)
    rng.shuffle(schools)

    def take(template, candidates, make, n=PER_TEMPLATE):
        got = 0
        for x in candidates:
            if got >= n:
                break
            if make(x):
                got += 1

    # 1. people at companies founded by ex-X (person -> employer -> founder -> past employer)
    def people_at_alumni_founded(x):
        rel = t.employees(t.companies_founded_by_ex(x))
        if not ok(rel):
            return False
        add("people_at_alumni_founded", "person", rng.choice([
            f"people working at companies founded by former {t.display[x]} employees",
            f"people who work at startups founded by ex-{t.display[x]} people"]), rel, 3,
            ["currently works at company C", f"C was founded by someone who used to work at {t.display[x]}"])
        return True
    take("people_at_alumni_founded", ex_names, people_at_alumni_founded)

    # 2. C-level executives at companies founded by ex-X
    def execs_at_alumni_founded(x):
        rel = t.employees(t.companies_founded_by_ex(x), level="C-Level")
        if not ok(rel):
            return False
        add("execs_at_alumni_founded", "person", rng.choice([
            f"C-level executives at companies founded by ex-{t.display[x]} employees",
            f"executives (C-suite) of companies whose founders used to work at {t.display[x]}"]), rel, 3,
            ["currently holds a C-level role at company C", f"C was founded by someone who used to work at {t.display[x]}"])
        return True
    take("execs_at_alumni_founded", ex_names[::-1], execs_at_alumni_founded)

    # 3. companies founded by ex-X (company -> founder -> past employer)
    def companies_alumni_founded(x):
        rel = {c for c in t.companies_founded_by_ex(x) if c in t.companies}
        if not ok(rel):
            return False
        add("companies_alumni_founded", "company", rng.choice([
            f"companies founded by former {t.display[x]} employees",
            f"startups started by ex-{t.display[x]} people"]), rel, 2,
            [f"a founder of the company used to work at {t.display[x]}"])
        return True
    take("companies_alumni_founded", ex_names[len(ex_names) // 3:], companies_alumni_founded)

    # 4. companies whose C-level executives studied at S (company -> exec -> school), role bound to the same job
    def companies_exec_school(s):
        rel = t.companies_with_staff(lambda pid, j: j["level"] == "C-Level" and s in t.people[pid]["schools"])
        if not ok(rel):
            return False
        add("companies_exec_school", "company", rng.choice([
            f"companies with a C-level executive who studied at {t.display['school:' + s]}",
            f"companies whose C-suite includes a {t.display['school:' + s]} alum"]), rel, 2,
            [f"a current C-level executive of the company attended {t.display['school:' + s]}"])
        return True
    take("companies_exec_school", schools, companies_exec_school)

    # 5. companies employing S alumni who previously worked at X (both facts on the same employee)
    pairs = Counter()
    ex_of = defaultdict(set)
    for x, ps in t.ex.items():
        for pid in ps:
            ex_of[pid].add(x)
    for pid, p in t.people.items():
        for s in p["schools"]:
            for x in ex_of[pid]:
                pairs[(s, x)] += 1
    pair_list = sorted(k for k, n in pairs.items() if n >= 3 and k[1] not in RENAMED and k[1] not in t.schoolish)
    rng.shuffle(pair_list)

    def companies_staff_school_and_ex(pair):
        s, x = pair
        rel = t.companies_with_staff(lambda pid, j: s in t.people[pid]["schools"] and pid in t.ex[x]
                                     and fold(t.cname(j["cid"])) != x)
        if not ok(rel):
            return False
        add("companies_staff_school_and_ex", "company", rng.choice([
            f"companies that employ {t.display['school:' + s]} alumni who previously worked at {t.display[x]}",
            f"companies with an employee who went to {t.display['school:' + s]} and used to work at {t.display[x]}"]),
            rel, 2, [f"one current employee both attended {t.display['school:' + s]} and used to work at {t.display[x]}"])
        return True
    take("companies_staff_school_and_ex", pair_list, companies_staff_school_and_ex)

    # 6. people at companies that employ former X employees (person -> employer -> colleague -> past employer)
    def people_alongside_ex(x):
        cids = {j["cid"] for pid in t.ex[x] for j in t.people[pid]["jobs"]
                if j["current"] and fold(t.cname(j["cid"])) != x}
        rel = t.employees(cids) - t.ex[x]
        if not ok(rel):
            return False
        add("people_alongside_ex", "person", rng.choice([
            f"people who work alongside former {t.display[x]} employees",
            f"people currently at companies that hired ex-{t.display[x]} staff"]), rel, 3,
            ["currently works at company C", f"C currently employs someone who used to work at {t.display[x]}",
             f"has not worked at {t.display[x]} themselves"])
        return True
    take("people_alongside_ex", ex_names[len(ex_names) // 2:], people_alongside_ex)
    return rows


def assign_splits(rows):
    by_template = defaultdict(list)
    for r in rows:
        by_template[r["template"]].append(r)
    for template, group in by_template.items():
        for i, r in enumerate(group):
            r["query_id"] = f"mh-{template}-{i:02d}"
        group.sort(key=lambda r: hashlib.sha1(r["query_id"].encode()).hexdigest())
        n_train = round(len(group) * TRAIN_SHARE)
        for i, r in enumerate(group):
            r["split"] = "train" if i < n_train else "heldout"
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir", type=Path)
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "multihop.jsonl")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    people, companies = load(a.data_dir)
    rows = assign_splits(build(Truth(people, companies), random.Random(a.seed)))
    rows.sort(key=lambda r: r["query_id"])
    with open(a.out, "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    print(Counter((r["template"], r["split"]) for r in rows))


if __name__ == "__main__":
    main()
