"""Small hand-curated vocabulary for normalising names, titles and places at ingest and resolution time.

Query understanding no longer uses any of it: the LLM parser reads values from the data, not from here.
"""

from __future__ import annotations


# Seniority levels, in the source data's own vocabulary (``management_level``), most senior first.
SENIORITY_LEVELS = (
    "C-Level", "President/Vice President", "Vice President", "Founder", "Owner", "Partner", "Head", "Director",
    "Manager", "Senior", "Specialist", "Intern",
)

# Title words -> the seniority level used when a source record has no ``management_level``
# (see normalize.seniority_from_title; checked in this order, most senior first).
TITLE_SENIORITY: dict[str, str] = {
    "chief": "C-Level",
    "vice president": "President/Vice President",
    "vp": "President/Vice President",
    "svp": "President/Vice President",
    "founder": "Founder",
    "co founder": "Founder",
    "partner": "Partner",
    "head": "Head",
    "director": "Director",
    "manager": "Manager",
    "senior": "Senior",
    "sr": "Senior",
    "intern": "Intern",
}

# C-suite abbreviations that make a title C-Level.
EXEC_TITLES = frozenset("ceo cto cfo coo cmo cio ciso cpo cro".split())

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
