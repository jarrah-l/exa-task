"""Hand-curated vocabulary for the people/companies domain.

Everything here is a heuristic about how people *write* queries and titles in this domain. It is kept
in one place so it can be reviewed, extended, or replaced by learned mappings without touching logic.
"""

from __future__ import annotations

import re

# Seniority levels, in the source data's own vocabulary (``management_level``), most senior first.
SENIORITY_LEVELS = (
    "C-Level", "President/Vice President", "Vice President", "Founder", "Owner", "Partner", "Head", "Director",
    "Manager", "Senior", "Specialist", "Intern",
)

# Words in a query (or a job title) that imply seniority levels.
SENIORITY_TERMS: dict[str, tuple[str, ...]] = {
    "senior": ("Senior",),
    "sr": ("Senior",),
    "staff": ("Senior",),
    "principal": ("Senior", "Director"),
    "lead": ("Senior", "Manager"),
    "manager": ("Manager",),
    "managers": ("Manager",),
    "director": ("Director",),
    "directors": ("Director",),
    "head": ("Head",),
    "heads": ("Head",),
    "vp": ("President/Vice President", "Vice President"),
    "svp": ("President/Vice President", "Vice President"),
    "evp": ("President/Vice President", "Vice President"),
    "vice president": ("President/Vice President", "Vice President"),
    "president": ("President/Vice President", "Vice President", "C-Level"),
    "chief": ("C-Level",),
    "c-level": ("C-Level",),
    "c level": ("C-Level",),
    "c-suite": ("C-Level",),
    "executive": ("C-Level", "President/Vice President", "Vice President", "Director", "Head"),
    "executives": ("C-Level", "President/Vice President", "Vice President", "Director", "Head"),
    "leader": ("C-Level", "President/Vice President", "Vice President", "Director", "Head", "Founder"),
    "leaders": ("C-Level", "President/Vice President", "Vice President", "Director", "Head", "Founder"),
    "leadership": ("C-Level", "President/Vice President", "Vice President", "Director", "Head", "Founder"),
    "founder": ("Founder",),
    "founders": ("Founder",),
    "co-founder": ("Founder",),
    "cofounder": ("Founder",),
    "co-founders": ("Founder",),
    "partner": ("Partner",),
    "partners": ("Partner",),
    "owner": ("Owner",),
    "intern": ("Intern",),
    "interns": ("Intern",),
}

# Title abbreviations -> phrases matched against job titles (left-anchored word match, see graph.py).
EXEC_TITLES: dict[str, tuple[str, ...]] = {
    "ceo": ("ceo", "chief executive"),
    "cto": ("cto", "chief technology", "chief technical"),
    "cfo": ("cfo", "chief financial"),
    "coo": ("coo", "chief operating"),
    "cmo": ("cmo", "chief marketing"),
    "cio": ("cio", "chief information officer"),
    "ciso": ("ciso", "chief information security"),
    "cpo": ("cpo", "chief product"),
    "cro": ("cro", "chief revenue"),
}

# Role nouns: query word -> title phrases that count as that role.
ROLE_TERMS: dict[str, tuple[str, ...]] = {
    "engineer": ("engineer", "developer", "swe", "programmer"),
    "developer": ("developer", "engineer", "programmer"),
    "swe": ("engineer", "developer", "swe"),
    "designer": ("designer",),
    "scientist": ("scientist",),
    "researcher": ("researcher", "research scientist"),
    "analyst": ("analyst",),
    "recruiter": ("recruiter", "talent acquisition", "sourcer"),
    "attorney": ("attorney", "lawyer", "counsel", "legal"),
    "lawyer": ("lawyer", "attorney", "counsel"),
    "counsel": ("counsel", "attorney", "lawyer"),
    "consultant": ("consultant",),
    "architect": ("architect",),
    "accountant": ("accountant", "cpa"),
    "teacher": ("teacher", "educator"),
    "professor": ("professor",),
    "nurse": ("nurse", "rn"),
    "physician": ("physician", "doctor", "md"),
    "investor": ("investor", "partner", "principal", "associate"),
    "product manager": ("product manager", "pm", "product lead"),
    "pm": ("product manager", "pm"),
    "rep": ("representative", "rep", "account executive", "sdr", "bdr"),
    "sdr": ("sdr", "sales development"),
    "bdr": ("bdr", "business development representative"),
    "account executive": ("account executive", "ae"),
    "chief of staff": ("chief of staff",),
    "operating partner": ("operating partner",),
}

# Department words (data's ``department`` vocabulary). Only treated as a function filter when they
# modify a role/seniority word ("sales leaders"), since alone they are usually topics.
FUNCTION_TERMS: dict[str, str] = {
    "engineering": "Engineering and Technical",
    "technical": "Engineering and Technical",
    "sales": "Sales",
    "marketing": "Marketing",
    "product": "Product",
    "design": "Design",
    "legal": "Legal",
    "finance": "Finance & Accounting",
    "accounting": "Finance & Accounting",
    "hr": "Human Resources",
    "people": "Human Resources",
    "recruiting": "Human Resources",
    "operations": "Operations",
    "ops": "Operations",
    "research": "Research",
    "consulting": "Consulting",
    "customer success": "Customer Service",
    "support": "Customer Service",
}

# Words that, following a function word, make it a function filter ("sales *leaders*").
FUNCTION_HEADS = frozenset(
    "leader leaders leadership executive executives manager managers director directors head heads "
    "rep reps team professionals people staff ops operations lead leads vp vps".split()
)

# Plural/generic nouns for "people" that carry no constraint.
PEOPLE_NOUNS = frozenset(
    "people person persons folks anyone someone individuals professionals employees employee staff "
    "members member team".split()
)

# Words that precede an employer mention ("engineers *at* google").
EMPLOYER_CUES = frozenset("at from for with of joined join joining leaving left ex ex- former formerly".split())
# Words that, if they follow a name, mark it as an employer ("*google* engineers").
EMPLOYER_TRAILERS = frozenset(
    "engineers engineer employees employee alumni staff people team folks executives leaders "
    "researchers designers salespeople reps".split()
)
# Words that mark a school mention.
EDUCATION_CUES = frozenset(
    "attended attend studied graduated grads grad graduates alumni alum degree students student "
    "phd phds masters mba bachelors".split()
)

# Temporal cue words for employment.
FORMER_CUES = ("former", "formerly", "ex-", "ex ", "previously", "used to", "no longer", "have since left",
               "has since left", "since left", "who left", "left ", "alumni", "alum ")
# Phrases that make a school/company mention describe a company's founders ("founded by Stanford grads").
FOUNDER_CUES = (" founded by ", " started by ", " founders ", " founder ", " co-founded by ", " cofounded by ")
# Verbs that make a company query about the people it took on ("companies that hire from Meta").
HIRE_CUES = frozenset("hire hires hired hiring recruit recruits recruited recruiting poach poached poaching".split())
# Phrases asking to rank by how many people match rather than whether any do ("the most", "how many").
COUNT_CUES = re.compile(r"\b(?:the most|most|how many|top(?: \d+)?|(?:largest|highest|biggest|greatest) "
                        r"(?:number|share) of)\b")
EVER_CUES = ("worked at", "has worked", "have worked", "who worked", "experience at", "background at", "ever")

# Words that make a query about companies rather than people.
COMPANY_TARGET_WORDS = frozenset(
    "companies company firms firm startups startup organizations organisations businesses "
    "vendors providers platforms agencies".split()
)

# Place aliases -> canonical place strings matched against normalised locations.
PLACE_ALIASES: dict[str, tuple[str, ...]] = {
    "sf": ("san francisco",),
    "san fran": ("san francisco",),
    "bay area": ("san francisco bay area", "bay area"),
    "silicon valley": ("san francisco bay area", "bay area"),
    "nyc": ("new york",),
    "new york city": ("new york",),
    "la": ("los angeles",),
    "us": ("united states",),
    "usa": ("united states",),
    "united states": ("united states",),
    "uk": ("united kingdom",),
}

# Metro areas we tag locations with at ingest, so "bay area" matches SF/Oakland/... profiles.
METROS: dict[str, tuple[str, ...]] = {
    "san francisco bay area": ("san francisco", "oakland", "berkeley", "san jose", "palo alto",
                               "mountain view", "menlo park", "sunnyvale", "redwood city", "san mateo"),
}

# Legal suffixes stripped from company names before matching.
COMPANY_SUFFIXES = frozenset(
    "inc inc. llc l.l.c. ltd ltd. limited corp corp. corporation co co. company plc gmbh ag sa bv "
    "pbc lp llp holdings group".split()
)
