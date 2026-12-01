"""Generate a small, exhaustively-judged set of "fuzzy role + structured filter" people queries.

Why: the synthetic set grades role intent with title regexes, which can't credit semantic
matches ("Senior Account Director" or "VP, Commercial Sales" as a "sales leader"). Here the
structured half of each query (current employer, past employer, school, or current industry)
is computed by code from corpus.Person, and the role half is judged by an LLM on EVERY person
who passes the structured filter. So truth is exact (not pooled) and the role match is semantic.

Each query:
  candidates   = everyone satisfying the structured filter (code)
  relevant_ids = candidates the judge marks "met" on the role criterion (about the CURRENT role)
Queries are kept only if MIN_REL <= |relevant| <= MAX_REL.

Judgments are cached append-only in qrels/role_semantic_judgments.jsonl, one line per
(query, person); the cache key is (spec_key, criterion hash, person_id), so reruns don't
re-call the API, and editing a role criterion re-judges just that query. Later lines win,
so a label can be hand-corrected by appending a line.

Usage:
  python generate_role_semantic.py --people /path/to/people_sf_5k.jsonl \\
      --key-file /Users/work_trial/query_router/open_router_key
  add --dry-run to print candidate counts and the number of LLM calls needed, without calling the API.
"""

import argparse
import hashlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from corpus import Person, load_people, person_card
from judge import PROVIDERS, LlmClient, append_jsonl
from run_eval import load_jsonl

HERE = Path(__file__).parent
MIN_CAND, MAX_CAND = 20, 300
MIN_REL, MAX_REL = 2, 80
MAX_CALLS = 600

# ---- role intents: what the phrase means, judged against the person's CURRENT role(s) ----

ROLES = {
    "sales_leaders": (
        "currently holds a sales leadership role: leads or manages a sales / business-development / revenue team or "
        "territory, or holds a senior account-leadership title. Counts: Sales Manager, Sales Director, Head/VP/SVP of "
        "Sales, Area/Regional VP, Chief Revenue Officer, Account Director / Senior Account Director / Strategic Account "
        "Director, VP Commercial, GM of a sales region. Does not count: individual-contributor Account Executives, "
        "SDRs/BDRs, sales engineers, or non-sales leaders."),
    "engineering_leadership": (
        "currently holds an engineering leadership role: manages engineers or leads an engineering organisation or "
        "team. Counts: Engineering Manager, Tech Lead / Engineering Lead, Director/Head/VP of Engineering, CTO, "
        "SVP/Chief Architect with org leadership, Software Development Manager. Does not count: individual-contributor "
        "engineers (even Senior/Staff/Principal) whose title shows no leadership, or non-engineering managers."),
    "go_to_market": (
        "currently works in a go-to-market function at any seniority: sales, business development, partnerships, "
        "marketing (product/growth/brand/content), customer success / account management, solutions or sales "
        "engineering, revenue / sales operations, or GTM strategy. Does not count: engineering, product management, "
        "design, finance, HR, legal, research, or general operations roles."),
    "finance": (
        "currently works in a finance function at any seniority: CFO, VP/Director/Head of Finance, controller, "
        "accounting, FP&A, treasury, tax, audit, financial analyst, finance manager, investor relations, corporate "
        "development/strategic finance. Working at a financial-services company in a non-finance role (e.g. engineer, "
        "marketer, recruiter, banker-branch operations) does not count; investment/banking roles whose work is "
        "financial analysis or capital allocation do count."),
    "product_leaders": (
        "currently holds a product-management leadership role: Group/Lead/Principal Product Manager, Director/Head/"
        "VP of Product, Chief Product Officer, or product lead of a product area. Does not count: Product Managers or "
        "Senior Product Managers without a lead/principal/group/director-level title, product designers, product "
        "marketers, or engineering leaders."),
    "security": (
        "currently works on security as their job: cybersecurity, information security, application/product/cloud/"
        "network security, security engineering, security operations, threat intelligence, security GRC/compliance, "
        "CISO, or a security product role. Does not count: physical security guards, financial 'securities', or roles "
        "that merely mention trust/safety in passing."),
    "data_analytics": (
        "currently works in a data or analytics role: data scientist, data analyst, business/product analytics, BI, "
        "analytics engineering, data engineering, quantitative analyst, head of data, or ML engineers/scientists whose "
        "work is data-centric. Does not count: general software engineers, financial analysts doing accounting, or "
        "people whose only link to data is the company they work for."),
    "recruiting_people_ops": (
        "currently works in recruiting or people operations: recruiter, sourcer, talent acquisition, HR / people "
        "partner, HR business partner, people operations, total rewards / compensation & benefits, learning & "
        "development, payroll, Chief People Officer / CHRO. Does not count: managers who hire as part of a different "
        "job, staffing-agency sales roles unless they recruit candidates, university admissions recruitment, "
        "career or executive coaches, executive assistants, talent management for artists/brands, or finance/"
        "admin/facilities roles that don't explicitly cover HR or people."),
    "customer_success": (
        "currently works in customer success or customer-facing post-sale roles: customer success manager/director, "
        "client/account manager focused on retention and adoption, customer support or customer experience, technical "
        "account manager, implementation/onboarding, or adoption roles. Does not count: new-business sales (AEs, "
        "SDRs), marketing, product roles, or general IT / technical consultants, solutions architects, engineers, "
        "founders/executives, and delivery or engagement managers on consulting projects whose title isn't about "
        "customer success, support, or account management."),
    "executives": (
        "currently holds an executive role: C-level (CEO, CTO, CFO, COO, CMO, etc.), President, Vice President / SVP / "
        "EVP, General Manager of a business unit, Managing Partner / General Partner, or founder-CEO. Does not count: "
        "Directors, Heads of a team below VP level, managers, or individual contributors."),
    "technical_founders": (
        "is currently a founder or co-founder of a company AND is technical: founder-CTO or engineering/research "
        "role at their company, or the profile shows a substantial technical background (software/hardware "
        "engineering, CS or engineering degree, research scientist). Does not count: non-technical founders, "
        "or technical people who are not currently founders."),
    "design_leaders": (
        "currently holds a design leadership role: Design Manager, Lead/Principal/Staff Designer, Head/Director/VP of "
        "Design, Creative Director, Chief Design Officer, or design lead of a product area. Does not count: designers "
        "without a lead/principal/manager-level title, or non-design leaders."),
    "ai_ml": (
        "currently works on AI/ML as the core of their role: machine-learning engineer, AI/ML researcher, research "
        "scientist or applied scientist in ML, AI engineer, ML-focused data scientist, or a product/engineering lead "
        "whose title is explicitly about AI/ML. Working at an AI company alone does not count."),
    "marketing": (
        "currently works in marketing at any seniority: product marketing, growth/performance marketing, brand, "
        "content, communications/PR, demand generation, marketing operations, CMO. Does not count: sales, customer "
        "success, or design roles."),
}

# ---- structured filters, computed by code ----

def current_at(*names):
    names = set(names)
    return lambda p: bool(names & set(p.current_companies))


def ex(*names):
    """Previously worked at one of these names and does not work at any of them now."""
    names = set(names)
    return lambda p: bool(names & set(p.past_companies)) and not (names & set(p.current_companies))


def studied_at(*names):
    names = set(names)
    return lambda p: bool(names & set(p.schools))


def in_industry(*names):
    names = set(names)
    return lambda p: bool(names & set(p.current_industries))


GOOGLE = ("Google", "Google Cloud", "Google DeepMind")
META = ("Meta", "Facebook")
AMAZON = ("Amazon", "Amazon Web Services (AWS)", "Amazon Web Services", "Amazon.com", "Amazon Lab126", "Amazon Music")
MICROSOFT = ("Microsoft", "Microsoft Corporation")
ORACLE = ("Oracle", "Oracle Corporation")
SALESFORCE_PAST = ("Salesforce", "Salesforce.com", "salesforce.com")
APPLE = ("Apple", "Apple Inc.", "Apple Computer")
DELOITTE = ("Deloitte", "Deloitte Consulting", "Deloitte & Touche, LLP")
STANFORD = ("Stanford University", "Stanford University Graduate School of Business", "Stanford University School of Engineering")
HAAS = ("University of California, Berkeley, Haas School of Business",
        "University of California, Berkeley - Walter A. Haas School of Business")
WHARTON = ("The Wharton School", "University of Pennsylvania - The Wharton School")
MIT = ("Massachusetts Institute of Technology", "MIT Sloan School of Management")
SFSU = ("San Francisco State University", "San Francisco State University, Lam Family College of Business",
        "San Francisco State University, College of Business")

# (query text, role key, filter kind, filter label, predicate, role-scope note for the judge)
# kind is one of current/past/school/industry and becomes the template "role_semantic_<kind>".
SPECS = [
    ("sales leaders at Salesforce", "sales_leaders", "current", "Salesforce", current_at("Salesforce"), "at Salesforce"),
    ("customer success people at Salesforce", "customer_success", "current", "Salesforce", current_at("Salesforce"), "at Salesforce"),
    ("marketing people at Salesforce", "marketing", "current", "Salesforce", current_at("Salesforce"), "at Salesforce"),
    ("engineering leadership at Salesforce", "engineering_leadership", "current", "Salesforce", current_at("Salesforce"), "at Salesforce"),
    ("go-to-market people at OpenAI", "go_to_market", "current", "OpenAI", current_at("OpenAI"), "at OpenAI"),
    ("recruiting and people ops at OpenAI", "recruiting_people_ops", "current", "OpenAI", current_at("OpenAI"), "at OpenAI"),
    ("engineering leadership at Uber", "engineering_leadership", "current", "Uber", current_at("Uber"), "at Uber"),
    ("data and analytics people at Uber", "data_analytics", "current", "Uber", current_at("Uber"), "at Uber"),
    ("product leaders at Airbnb", "product_leaders", "current", "Airbnb", current_at("Airbnb"), "at Airbnb"),
    ("design leaders at Airbnb", "design_leaders", "current", "Airbnb", current_at("Airbnb"), "at Airbnb"),
    ("people who work on security at Wells Fargo", "security", "current", "Wells Fargo", current_at("Wells Fargo"), "at Wells Fargo"),
    ("go-to-market people at DoorDash", "go_to_market", "current", "DoorDash", current_at("DoorDash"), "at DoorDash"),
    ("design leaders at Autodesk", "design_leaders", "current", "Autodesk", current_at("Autodesk"), "at Autodesk"),
    ("sales leaders at Databricks", "sales_leaders", "current", "Databricks", current_at("Databricks"), "at Databricks"),
    ("engineering leadership at Meta", "engineering_leadership", "current", "Meta", current_at("Meta"), "at Meta"),
    ("go-to-market people at Anthropic", "go_to_market", "current", "Anthropic", current_at("Anthropic"), "at Anthropic"),
    ("people in finance at Chime", "finance", "current", "Chime", current_at("Chime"), "at Chime"),
    ("AI/ML people at Google", "ai_ml", "current", "Google", current_at(*GOOGLE), "at Google (incl. Google DeepMind / Google Cloud)"),
    ("ex-Google product leaders", "product_leaders", "past", "Google", ex(*GOOGLE), None),
    ("former Google engineers now in engineering leadership", "engineering_leadership", "past", "Google", ex(*GOOGLE), None),
    ("ex-Meta product leaders", "product_leaders", "past", "Meta/Facebook", ex(*META), None),
    ("ex-Apple design leaders", "design_leaders", "past", "Apple", ex(*APPLE), None),
    ("former Microsoft employees who are now executives", "executives", "past", "Microsoft", ex(*MICROSOFT), None),
    ("ex-LinkedIn sales leaders", "sales_leaders", "past", "LinkedIn", ex("LinkedIn"), None),
    ("ex-Oracle sales leaders", "sales_leaders", "past", "Oracle", ex(*ORACLE), None),
    ("ex-Salesforce people now in customer success", "customer_success", "past", "Salesforce", ex(*SALESFORCE_PAST), None),
    ("ex-Uber data and analytics people", "data_analytics", "past", "Uber", ex("Uber"), None),
    ("ex-Amazon product leaders", "product_leaders", "past", "Amazon", ex(*AMAZON), None),
    ("ex-Twitter engineering leadership", "engineering_leadership", "past", "Twitter", ex("Twitter"), None),
    ("ex-McKinsey executives", "executives", "past", "McKinsey & Company", ex("McKinsey & Company"), None),
    ("ex-Deloitte people now working in finance", "finance", "past", "Deloitte", ex(*DELOITTE), None),
    ("Stanford alumni in go-to-market roles", "go_to_market", "school", "Stanford", studied_at(*STANFORD), None),
    ("technical founders who went to Stanford", "technical_founders", "school", "Stanford", studied_at(*STANFORD), None),
    ("Berkeley Haas alumni working in marketing", "marketing", "school", "UC Berkeley Haas", studied_at(*HAAS), None),
    ("Harvard Business School alumni who are executives", "executives", "school", "Harvard Business School", studied_at("Harvard Business School"), None),
    ("Wharton alumni working in finance", "finance", "school", "Wharton", studied_at(*WHARTON), None),
    ("Carnegie Mellon alumni working in AI/ML", "ai_ml", "school", "Carnegie Mellon University", studied_at("Carnegie Mellon University"), None),
    ("MIT alumni who are technical founders", "technical_founders", "school", "MIT", studied_at(*MIT), None),
    ("Y Combinator technical founders", "technical_founders", "school", "Y Combinator", studied_at("Y Combinator"), None),
    ("SF State alumni in recruiting or HR", "recruiting_people_ops", "school", "San Francisco State University", studied_at(*SFSU), None),
    ("sales leaders at cybersecurity companies", "sales_leaders", "industry", "Computer and Network Security", in_industry("Computer and Network Security"), "at their cybersecurity employer"),
    ("people who work on security in financial services", "security", "industry", "Financial Services", in_industry("Financial Services"), "at their financial-services employer"),
    ("AI/ML people at biotech companies", "ai_ml", "industry", "Biotechnology Research", in_industry("Biotechnology Research"), "at their biotech employer"),
    ("customer success people at IT services and consulting firms", "customer_success", "industry", "IT Services and IT Consulting", in_industry("IT Services and IT Consulting"), "at their IT-services employer"),
    ("data and analytics people in healthcare", "data_analytics", "industry", "Hospitals and Health Care", in_industry("Hospitals and Health Care"), "at their healthcare employer"),
    ("product leaders at online marketplaces", "product_leaders", "industry", "Internet Marketplace Platforms", in_industry("Internet Marketplace Platforms"), "at their marketplace employer"),
    ("executives at investment management firms", "executives", "industry", "Investment Management", in_industry("Investment Management"), "at their investment-management employer"),
]

FILTER_TEXT = {
    "current": "currently works at {label}",
    "past": "previously worked at {label} and does not work there now",
    "school": "attended {label}",
    "industry": "current employer's industry is {label}",
}

PROMPT = """You are labelling people for a search-evaluation dataset. For EACH person below, decide whether
their record meets this role criterion:

ROLE CRITERION: {criterion}
{scope}
Rules:
- Judge only the person's CURRENT role(s): experience rows marked [CURRENT] plus the headline. Past roles
  matter only as background (e.g. for "technical"), never as the role itself.
- Judge only from the record, not outside knowledge. Interpret titles semantically: a title doesn't need to
  use the same words as the criterion (e.g. "Senior Account Director" or "VP, Commercial Sales" can be a
  sales leader; "Member of Technical Staff, Applied ML" is AI/ML).
- If the record doesn't show enough to say the criterion is met, answer "not_met".
- Ignore every other attribute (employer, school, location): those are checked separately.

People:
{cards}

Reply with JSON: {{"labels": {{"<person id>": {{"verdict": "met" | "not_met", "reason": "<one short line>"}}, ...}}}}
with exactly one entry per person id listed above."""


def spec_key(spec) -> str:
    _, role, kind, label, _, scope = spec
    return f"{role}|{kind}:{label}|{scope or ''}"


def criterion_hash(role: str) -> str:
    return hashlib.sha1(ROLES[role].encode()).hexdigest()[:10]


def batches(items: list, size: int) -> list[list]:
    n = max(1, -(-len(items) // size))  # spread evenly instead of leaving a tiny last batch
    step = -(-len(items) // n)
    return [items[i:i + step] for i in range(0, len(items), step)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--people", required=True, help="path to people_sf_5k.jsonl")
    parser.add_argument("--out", default=str(HERE / "sets" / "role_semantic.jsonl"))
    parser.add_argument("--judgments", default=str(HERE / "qrels" / "role_semantic_judgments.jsonl"))
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--provider", choices=list(PROVIDERS), default="openrouter")
    parser.add_argument("--model", help="judge model (default depends on provider)")
    parser.add_argument("--key-file")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    people = load_people(args.people)
    judgments_path = Path(args.judgments)
    judgments_path.parent.mkdir(parents=True, exist_ok=True)

    # (spec_key, criterion hash, person id) -> verdict row; later lines win.
    cache = {(j["spec_key"], j["criterion_hash"], j["person_id"]): j for j in load_jsonl(judgments_path)}

    plans = []  # (spec, candidates)
    for spec in SPECS:
        text, role, kind, label, predicate, _ = spec
        candidates = sorted(pid for pid, p in people.items() if predicate(p))
        if not (MIN_CAND <= len(candidates) <= MAX_CAND):
            print(f"skip (candidates={len(candidates)}): {text}")
            continue
        plans.append((spec, candidates))

    work = []  # (spec, [person ids]) batches still needing a label
    for spec, candidates in plans:
        key, h = spec_key(spec), criterion_hash(spec[1])
        todo = [pid for pid in candidates if (key, h, pid) not in cache]
        work += [(spec, b) for b in batches(todo, args.batch_size)] if todo else []
    total = sum(len(c) for _, c in plans)
    print(f"{len(plans)} queries, {total} (query, person) pairs, {total - sum(len(b) for _, b in work)} cached, "
          f"{len(work)} LLM calls needed")
    if len(work) > MAX_CALLS:
        raise SystemExit(f"refusing: {len(work)} calls exceeds the {MAX_CALLS}-call budget")

    if args.dry_run:
        if work:
            spec, batch = work[0]
            print("\nexample prompt:\n" + build_prompt(spec, [people[pid] for pid in batch]))
        return

    if work:
        llm = LlmClient(args.provider, args.model, args.key_file)
        lock = threading.Lock()
        calls = {"ok": 0, "failed": 0}

        def run(item):
            spec, batch = item
            key, h = spec_key(spec), criterion_hash(spec[1])
            pending = list(batch)
            for _ in range(3):  # re-ask for any ids the model left out
                if not pending:
                    break
                try:
                    reply = llm.json_completion(build_prompt(spec, [people[pid] for pid in pending]))
                    labels = reply.get("labels", {})
                    with lock:
                        calls["ok"] += 1
                except Exception as e:
                    with lock:
                        calls["failed"] += 1
                    print(f"failed {spec[0]!r} batch of {len(pending)}: {type(e).__name__}: {e}")
                    return
                done = []
                for pid in pending:
                    label = labels.get(pid)
                    if not isinstance(label, dict) or label.get("verdict") not in ("met", "not_met"):
                        continue
                    row = {"query": spec[0], "spec_key": key, "criterion_hash": h, "person_id": pid,
                           "verdict": label["verdict"], "reason": str(label.get("reason", ""))[:300],
                           "judge_model": llm.model, "judged_at": datetime.now(timezone.utc).isoformat()}
                    append_jsonl(judgments_path, row, lock)
                    with lock:
                        cache[(key, h, pid)] = row
                    done.append(pid)
                pending = [pid for pid in pending if pid not in done]
            if pending:
                print(f"unlabelled after retries for {spec[0]!r}: {pending}")

        with ThreadPoolExecutor(min(args.workers, 8)) as ex_:
            list(ex_.map(run, work))
        print(f"LLM calls: {calls['ok']} ok, {calls['failed']} failed")

    queries, report = [], []
    for spec, candidates in plans:
        text, role, kind, label, _, _ = spec
        key, h = spec_key(spec), criterion_hash(role)
        labelled = [cache.get((key, h, pid)) for pid in candidates]
        missing = sum(1 for j in labelled if j is None)
        relevant = sorted(pid for pid, j in zip(candidates, labelled) if j and j["verdict"] == "met")
        keep = missing == 0 and MIN_REL <= len(relevant) <= MAX_REL
        report.append((text, len(candidates), len(relevant), missing, keep))
        if not keep:
            continue
        queries.append({
            "query_id": f"rs-{len(queries) + 1:04d}",
            "query": text,
            "source": "role_semantic",
            "entity_type": "person",
            "category": "hybrid",
            "template": f"role_semantic_{kind}",
            "constraints": [FILTER_TEXT[kind].format(label=label), f"current role: {role.replace('_', ' ')} ({ROLES[role]})"],
            "relevant_ids": relevant,
            "complete": True,
            "role": role,
            "n_candidates": len(candidates),
        })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for q in queries:
            f.write(json.dumps(q) + "\n")
    print(f"\n{'query':62s} {'cand':>5s} {'rel':>4s}  kept")
    for text, n_cand, n_rel, missing, keep in report:
        note = "yes" if keep else ("no (unlabelled %d)" % missing if missing else "no (relevant out of range)")
        print(f"{text:62s} {n_cand:5d} {n_rel:4d}  {note}")
    print(f"\nwrote {len(queries)} queries to {out}")


def build_prompt(spec, persons: list[Person]) -> str:
    _, role, _, _, _, scope = spec
    scope_line = (f"The role must be one the person holds {scope} (a current role elsewhere doesn't count).\n"
                  if scope else "")
    cards = "\n\n".join(f"### Person id: {p.id}\n{person_card(p)}" for p in persons)
    return PROMPT.format(criterion=ROLES[role], scope=scope_line, cards=cards)


if __name__ == "__main__":
    main()
