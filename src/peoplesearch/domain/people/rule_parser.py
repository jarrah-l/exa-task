"""Fast rule-based query parser (no network; typically well under 10 ms).

It is the latency floor of the system: the LLM parser runs alongside it and wins when it answers in
time. Rules are intentionally conservative. Anything not confidently recognised is left in the
residual text query, where hybrid search still handles it, rather than being forced into a filter.

The parse is a series of extractors over the folded token list. Each claims ("consumes") the tokens
it understood; whatever is left becomes ``text_query``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from peoplesearch.core.plan import Aggregate, Constraint, Op, QueryPlan, Temporal
from peoplesearch.core.text import STOPWORDS

from .catalog import CATALOG, COMPANY, PERSON
from .gazetteer import Gazetteer
from .normalize import fold
from .vocab import (
    COMPANY_TARGET_WORDS, COUNT_CUES, EDUCATION_CUES, EMPLOYER_CUES, EMPLOYER_TRAILERS, EVER_CUES, EXEC_TITLES,
    FORMER_CUES, FOUNDER_CUES, FUNCTION_HEADS, HIRE_CUES, FUNCTION_TERMS, PEOPLE_NOUNS, PLACE_ALIASES, ROLE_TERMS, SENIORITY_TERMS,
)

MAX_NAME_TOKENS = 5
PLACE_CUES = frozenset("in based located near around".split())
LIST_JOINERS = frozenset("or and , / &".split())
# Words that never start or form an entity name on their own, even if some company is called that.
NOT_A_NAME = STOPWORDS | PEOPLE_NOUNS | COMPANY_TARGET_WORDS | frozenset(
    "work works working worked based currently employed current former senior head new top large major "
    "big small ai data search sales product marketing engineering design legal research finance tech "
    "technology software startup startups us usa".split()
) | frozenset(SENIORITY_TERMS) | frozenset(ROLE_TERMS) | frozenset(FUNCTION_TERMS) | HIRE_CUES
FILLER = frozenset(
    "based working work works currently employed matching who that whose people co now since left "
    "former formerly previously ex no longer ever worked attended alumni grads graduates role roles".split()
) | HIRE_CUES
# Modifiers that make seniority a preference rather than a hard filter: "senior engineers" should
# rank seniors first, not hide a strong "Staff Engineer" whose level the data labels "Specialist".
SOFT_SENIORITY = frozenset("senior sr staff principal lead".split())


@dataclass
class _Ctx:
    tokens: list[str]
    consumed: list[bool]
    # Tokens that were understood as role words: excluded from the residual unless other residual
    # content exists, in which case they help phrase the semantic query ("backend *engineer*").
    role_tokens: set[int] = field(default_factory=set)
    constraints: list[Constraint] = field(default_factory=list)
    limit: int | None = None

    @property
    def text(self) -> str:
        return " ".join(self.tokens)

    def free(self, i: int, j: int) -> bool:
        return not any(self.consumed[i:j])

    def take(self, i: int, j: int) -> None:
        for k in range(i, j):
            self.consumed[k] = True

    def prev(self, i: int, n: int = 1) -> list[str]:
        return self.tokens[max(0, i - n):i]


def _singular(word: str) -> str:
    return word[:-1] if word.endswith("s") and not word.endswith("ss") and len(word) > 3 else word


class RuleParser:
    name = "rules"

    def __init__(self, gazetteer: Gazetteer):
        self.gaz = gazetteer

    async def parse(self, query: str, target: str | None = None) -> QueryPlan:
        return self.parse_sync(query, target)

    def parse_sync(self, query: str, target: str | None = None) -> QueryPlan:
        tokens = fold(query.replace(",", " , ").replace("/", " / ")).split()
        ctx = _Ctx(tokens, [False] * len(tokens))
        target = target or self._target(tokens)

        self._similar(ctx, target)
        self._ranges(ctx, target)
        self._schools(ctx, target)
        self._employers(ctx, target)
        self._places(ctx, target)
        if target == PERSON:
            self._roles(ctx)
        if target == COMPANY:
            self._aggregate(ctx)

        plan = QueryPlan(query=query, target=target, constraints=ctx.constraints, limit=ctx.limit, parser=self.name)
        plan.text_query = self._residual(ctx)
        return plan

    # ------------------------------------------------------------------ extractors

    @staticmethod
    def _target(tokens: list[str]) -> str:
        """Companies if a company noun ("companies", "firms") appears before anything person-like.

        "email marketing companies like X" → company; "head of AI at companies like X" → person.
        """
        for t in tokens:
            s = _singular(t)
            if t in PEOPLE_NOUNS or s in ROLE_TERMS or t in SENIORITY_TERMS or s in EXEC_TITLES or t in EMPLOYER_CUES:
                return PERSON
            if t in COMPANY_TARGET_WORDS:
                return COMPANY
        return PERSON

    def _similar(self, ctx: _Ctx, target: str) -> None:
        """'companies like X' / 'similar to X' → similar_company (resolved later by expansion)."""
        m = re.search(r"\b(?:similar to|like|such as|comparable to)\s+(.+?)(?=\s+(?:based|in|with|that|who|and|or|at|,)\b|$)",
                      ctx.text)
        if not m:
            return
        name = m.group(1).strip()
        start = len(ctx.text[: m.start()].split())
        end = start + len(ctx.text[m.start(): m.end()].split())
        ctx.take(start, end)
        # For people, "at companies like X" is a hard employer filter. For company search the look-alikes
        # are a boost: the rest of the query ("email marketing") still decides what qualifies.
        for_people = target == PERSON
        ctx.constraints.append(Constraint(
            field="similar_company", op=Op.SIMILAR, value={"name": name}, required=for_people,
            temporal=Temporal.CURRENT if for_people else Temporal.ANY, raw=m.group(0)))

    _NUM = r"(\d[\d,]*(?:\.\d+)?)\s*(k|m|mm|b|bn|million|billion)?"
    _SCALE = {"k": 1e3, "m": 1e6, "mm": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9}

    def _ranges(self, ctx: _Ctx, target: str) -> None:
        text = ctx.text
        has_edu = any(t in EDUCATION_CUES for t in ctx.tokens)
        # headcount: "50 - 500 person companies", "company size 150 - 600 employees"
        for m in re.finditer(r"(\d[\d,]*)\s*(?:-|to|\s)\s*(\d[\d,]*)\s*(?:person|people|employees?|staff|headcount)", text):
            lo, hi = (float(x.replace(",", "")) for x in m.groups())
            self._claim(ctx, m, Constraint(field="employer_size" if target == PERSON else "headcount",
                                           op=Op.RANGE, value=[lo, hi], raw=m.group(0)))
        # graduation years: "from 2000 - 2010" in an education context
        for m in re.finditer(r"((?:19|20)\d\d)\s*(?:-|to|\s)\s*((?:19|20)\d\d)", text):
            if has_edu and target == PERSON:
                self._claim(ctx, m, Constraint(field="graduation_year", op=Op.RANGE,
                                               value=[float(m.group(1)), float(m.group(2))], raw=m.group(0)))
            elif target == COMPANY and re.search(r"founded", text[: m.start()][-30:]):
                self._claim(ctx, m, Constraint(field="founded_year", op=Op.RANGE,
                                               value=[float(m.group(1)), float(m.group(2))], raw=m.group(0)))
        if target == COMPANY:
            # funding / revenue thresholds: "raised at least $2m", "revenue over 500 million"
            for m in re.finditer(r"(raised|funding|revenue)\D{0,25}?(at least|over|more than|above|under|less than|below)?\s*"
                                 + self._NUM, text):
                kind, cmp_, num, unit = m.groups()
                amount = float(num.replace(",", "")) * self._SCALE.get(unit or "", 1)
                value = [None, amount] if cmp_ in ("under", "less than", "below") else [amount, None]
                fld = "revenue" if kind == "revenue" else "total_funding"
                self._claim(ctx, m, Constraint(field=fld, op=Op.RANGE, value=value, raw=m.group(0)))

    @staticmethod
    def _claim(ctx: _Ctx, m: re.Match, c: Constraint) -> None:
        start = len(ctx.text[: m.start()].split())
        end = start + len(m.group(0).split())
        if ctx.free(start, end):
            ctx.take(start, end)
            ctx.constraints.append(c)

    def _mentions(self, ctx: _Ctx, lookup) -> list[tuple[int, int, list[str]]]:
        """Longest-first n-gram matches of unconsumed tokens against a name table."""
        out, i, n = [], 0, len(ctx.tokens)
        while i < n:
            for size in range(min(MAX_NAME_TOKENS, n - i), 0, -1):
                span = ctx.tokens[i:i + size]
                if not ctx.free(i, i + size) or (size == 1 and span[0] in NOT_A_NAME) or span[0] in STOPWORDS:
                    continue
                keys = lookup(" ".join(span))
                if keys:
                    out.append((i, i + size, keys))
                    i += size
                    break
            else:
                i += 1
        return out

    def _schools(self, ctx: _Ctx, target: str) -> None:
        if not any(t in EDUCATION_CUES for t in ctx.tokens):
            return
        chain: list[tuple[int, int, list[str]]] = []
        for m in self._mentions(ctx, self.gaz.school):
            if ctx.prev(m[0]) and ctx.prev(m[0])[0] in PLACE_CUES - {"in"}:
                continue  # "based in X" is a place even if a school shares the name
            if chain and not all(t in LIST_JOINERS for t in ctx.tokens[chain[-1][1]:m[0]]):
                self._add_schools(ctx, chain, target)
                chain = []
            chain.append(m)
        if chain:
            self._add_schools(ctx, chain, target)

    def _add_schools(self, ctx: _Ctx, chain: list[tuple[int, int, list[str]]], target: str) -> None:
        for i, j, _ in chain:
            ctx.take(i, j)
        # For company search a school describes the company's people ("startups founded by Purdue grads").
        if target == COMPANY:
            founded = any(cue in f" {ctx.text} " for cue in FOUNDER_CUES)
            fld = "founder_school" if founded else "staff_school"
        else:
            fld = "school"
        ctx.constraints.append(Constraint(
            field=fld, op=Op.IN,
            value=[self.gaz.display.get(keys[0], " ".join(ctx.tokens[i:j])) for i, j, keys in chain],
            resolved=[k for _, _, keys in chain for k in keys],
            raw=" ".join(ctx.tokens[chain[0][0]:chain[-1][1]])))

    def _employers(self, ctx: _Ctx, target: str) -> None:
        mentions = self._mentions(ctx, self.gaz.company)
        # Chains: mentions joined only by "or"/"and"/"," form one list ("google or yahoo engineers").
        chains: list[list[tuple[int, int, list[str]]]] = []
        for m in mentions:
            if chains and all(t in LIST_JOINERS for t in ctx.tokens[chains[-1][-1][1]:m[0]]) and m[0] - chains[-1][-1][1] <= 2:
                chains[-1].append(m)
            else:
                chains.append([m])
        global_former = any(c in f" {ctx.text} " for c in (" no longer ", " since left ", " who left "))
        for chain in chains:
            first, last = chain[0], chain[-1]
            before = ctx.prev(first[0], 2)
            after = ctx.tokens[last[1]:last[1] + 1]
            # Company names are often ordinary words ("Forward", "Harness"), so a mention only counts
            # with a cue: "at X", "former X", "X engineers", ...
            if not (set(before) & EMPLOYER_CUES or set(after) & EMPLOYER_TRAILERS):
                continue
            if target == COMPANY:
                for i, j, keys in chain:
                    ctx.take(i, j)
                # "companies with ex-Uber people" describes the company's staff, not the company itself.
                window = " " + " ".join(ctx.tokens[max(0, first[0] - 3):first[0]]) + " "
                about_staff = (any(c in window for c in FORMER_CUES) or bool(set(after) & EMPLOYER_TRAILERS)
                               or bool(set(ctx.tokens[:first[0]]) & HIRE_CUES))
                ctx.constraints.append(Constraint(field="staff_past_employer" if about_staff else "company", op=Op.IN,
                                                  value=[" ".join(ctx.tokens[i:j]) for i, j, _ in chain],
                                                  resolved=[k for _, _, ks in chain for k in ks]))
                continue
            window = " " + " ".join(ctx.tokens[max(0, first[0] - 5):first[0]]) + " "
            if global_former or any(f" {c.strip()} " in window for c in FORMER_CUES):
                temporal = Temporal.FORMER
            elif any(f" {c} " in window or c in window for c in EVER_CUES):
                temporal = Temporal.ANY
            else:
                temporal = Temporal.CURRENT
            for i, j, _ in chain:
                ctx.take(i, j)
            ctx.constraints.append(Constraint(
                field="employer", op=Op.IN, temporal=temporal,
                value=[self.gaz.display.get(ks[0], " ".join(ctx.tokens[i:j])) for i, j, ks in chain],
                resolved=[k for _, _, ks in chain for k in ks],
                raw=" ".join(ctx.tokens[first[0]:last[1]])))
            # Consume the cue words too, so they do not pollute the text query.
            for k in range(max(0, first[0] - 2), first[0]):
                if ctx.tokens[k] in EMPLOYER_CUES:
                    ctx.consumed[k] = True

    @staticmethod
    def _aggregate(ctx: _Ctx) -> None:
        """'companies that hire the most from X' / 'how many ...': rank the countable constraint by count.

        Company queries only: in person queries "most" is too often an adverb ("most senior engineers at
        Google") for a keyword rule to tell apart; the LLM parser handles counted person queries."""
        counted = next((c for c in ctx.constraints if (spec := CATALOG.get(c.field)) and spec.countable), None)
        m = COUNT_CUES.search(ctx.text)
        if counted is None or m is None:
            return
        counted.aggregate, counted.required = Aggregate.COUNT, True
        start = len(ctx.text[: m.start()].split())
        ctx.take(start, start + len(m.group(0).split()))
        if (n := re.search(r"\btop (\d+)\b", m.group(0))) and int(n.group(1)) > 0:
            ctx.limit = int(n.group(1))

    def _places(self, ctx: _Ctx, target: str) -> None:
        fld = "location" if target == PERSON else "company_location"
        for i, tok in enumerate(ctx.tokens):
            if tok not in PLACE_CUES or ctx.consumed[i]:
                continue
            j = i + 1
            while j < len(ctx.tokens) and ctx.tokens[j] in ("in", "the", "greater"):
                j += 1
            # Longest known place starting at j; otherwise, after "based in", accept 1–2 unknown words.
            match = None
            for size in range(min(4, len(ctx.tokens) - j), 0, -1):
                name = " ".join(ctx.tokens[j:j + size])
                if ctx.free(j, j + size) and (name in self.gaz.places or name in PLACE_ALIASES):
                    match = (j, j + size, name)
                    break
            if match is None and tok in ("based", "located") and j < len(ctx.tokens):
                k = j
                while k < len(ctx.tokens) and k < j + 2 and ctx.tokens[k] not in STOPWORDS | LIST_JOINERS:
                    k += 1
                if k > j:
                    match = (j, k, " ".join(ctx.tokens[j:k]))
            if match is None:
                continue
            a, b, name = match
            # "NYC or SF": pick up a second place joined by or/and.
            names = [name]
            if b + 1 < len(ctx.tokens) and ctx.tokens[b] in ("or", "and"):
                nxt = ctx.tokens[b + 1]
                if nxt in self.gaz.places or nxt in PLACE_ALIASES:
                    names.append(nxt)
                    b += 2
            ctx.take(i, b)
            values = [v for n in names for v in PLACE_ALIASES.get(n, (n,))]
            ctx.constraints.append(Constraint(field=fld, op=Op.MATCH, value=values, raw=" ".join(ctx.tokens[i:b])))

    def _roles(self, ctx: _Ctx) -> None:
        toks = ctx.tokens
        employer = [c for c in ctx.constraints if c.field in ("employer", "similar_company")]
        # Role words describe the same job as the employer mention ("former zoominfo *sales reps*").
        temporal = employer[0].temporal if len(employer) == 1 else Temporal.CURRENT
        titles: list[str] = []
        levels: list[str] = []
        soft_levels: list[str] = []
        functions: list[str] = []

        def claim(i: int, j: int) -> None:
            ctx.take(i, j)
            ctx.role_tokens.update(range(i, j))

        i = 0
        while i < len(toks):
            t = toks[i]
            if ctx.consumed[i]:
                i += 1
                continue
            # "head of data", "vp of sales", "director of engineering", "chief product officer"
            if t in ("head", "heads", "vp", "director", "directors", "svp") and i + 2 < len(toks) and toks[i + 1] == "of":
                j = i + 2
                while j < len(toks) and j < i + 4 and not ctx.consumed[j] and toks[j] not in STOPWORDS | LIST_JOINERS | FILLER:
                    j += 1
                titles.append(" ".join([_singular(t)] + toks[i + 1:j]))
                claim(i, j)
                i = j
                continue
            if t == "chief" and "officer" in toks[i + 1:i + 4]:
                j = toks.index("officer", i + 1) + 1
                titles.append(" ".join(toks[i:j]))
                claim(i, j)
                i = j
                continue
            two = " ".join(toks[i:i + 2])
            three = " ".join(toks[i:i + 3])
            if three in ROLE_TERMS or two in ROLE_TERMS:
                phrase = three if three in ROLE_TERMS else two
                titles.extend(ROLE_TERMS[phrase])
                claim(i, i + len(phrase.split()))
                i += len(phrase.split())
                continue
            s = _singular(t)
            if s in EXEC_TITLES:
                titles.extend(EXEC_TITLES[s])
                claim(i, i + 1)
            elif s in ("founder", "cofounder") or t in ("co-founders", "co-founder"):
                titles.append("founder")
                claim(i, i + 1)
            elif s in ROLE_TERMS:
                titles.extend(ROLE_TERMS[s])
                claim(i, i + 1)
            elif t in SENIORITY_TERMS or two in SENIORITY_TERMS:
                key = two if two in SENIORITY_TERMS else t
                (soft_levels if key in SOFT_SENIORITY else levels).extend(SENIORITY_TERMS[key])
                claim(i, i + len(key.split()))
                i += len(key.split())
                continue
            elif t in FUNCTION_TERMS and (
                (i + 1 < len(toks) and toks[i + 1] in FUNCTION_HEADS) or (i > 0 and toks[i - 1] == "in")
            ):
                functions.append(FUNCTION_TERMS[t])
                claim(i, i + 1)
            i += 1

        def add(fld: str, op: Op, values: list[str], required: bool = True) -> None:
            if values:
                ctx.constraints.append(Constraint(field=fld, op=op, value=list(dict.fromkeys(values)),
                                                  temporal=temporal, required=required))
        add("title", Op.MATCH, titles)
        add("seniority", Op.IN, levels)
        add("seniority", Op.IN, [lv for lv in soft_levels if lv not in levels], required=False)
        add("function", Op.IN, functions)

    @staticmethod
    def _residual(ctx: _Ctx) -> str | None:
        drop = STOPWORDS | PEOPLE_NOUNS | FILLER | COMPANY_TARGET_WORDS | LIST_JOINERS
        rest = [t for i, t in enumerate(ctx.tokens) if not ctx.consumed[i] and t not in drop]
        if not rest:
            return None
        # Re-add role words so the semantic query reads naturally ("backend engineer").
        keep = [t for i, t in enumerate(ctx.tokens)
                if (not ctx.consumed[i] or i in ctx.role_tokens) and t not in drop]
        return " ".join(keep)
