"""Raw records -> graph nodes, relationships and text chunks, as a domain's ``ingest.toml`` describes.

The mapping language is small: a value is a JMESPath expression over the record being mapped, followed
by named transforms. Everything about the corpus (which file holds what, which source field becomes
which property, how stub records are filled, how chunk text reads) lives in the config.

Value specs:
    "expr"                                 a JMESPath expression
    {path = "expr", then = [transforms]}   an expression, then transforms in order
    {first = [spec, ...]}                  the first non-empty value
    {parts = [spec, ...], then = [...]}    a list of values
    {const = value}                        a constant
    {score = [...], clip, round}           a weighted sum of terms in [0, 1] (log / linear / present)

Names available to expressions besides the record's own fields: ``_row`` (properties computed so far),
``_owner`` (the node a relationship row belongs to), ``_far`` (the node it points at), ``_to`` (that
node's key) and ``_index`` (the running number of the relationship row).
"""

from __future__ import annotations

import io
import json
import math
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator

import jmespath

from ..names import Names, fold, padded


@dataclass
class GraphData:
    nodes: dict[str, dict[str, dict]] = field(default_factory=dict)  # node type -> key -> properties
    links: dict[str, list[dict]] = field(default_factory=dict)  # relationship -> rows (``_from``, ``_to``)
    chunks: dict[str, list[dict]] = field(default_factory=dict)  # text collection -> rows

    def count(self) -> dict[str, int]:
        return {**{k: len(v) for k, v in self.nodes.items()}, **{k: len(v) for k, v in self.links.items()},
                **{k: len(v) for k, v in self.chunks.items()}}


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


# ---------------------------------------------------------------- values

def _empty(v: Any) -> bool:
    return v is None or v == "" or v == [] or v == {}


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


class Values:
    """Evaluates value specs; holds the transforms, which need the domain's name rules and classifiers."""

    def __init__(self, names: Names, classifiers: dict[str, list[tuple[tuple[str, ...], str]]]):
        self.names = names
        self.classifiers = classifiers
        self._compiled: dict[str, Any] = {}

    def __call__(self, spec: Any, ctx: dict[str, Any]) -> Any:
        if isinstance(spec, str):
            return self._path(spec, ctx)
        if "const" in spec:
            return _copy(spec["const"])
        if "first" in spec:
            value = None
            for s in spec["first"]:
                value = self(s, ctx)
                if not _empty(value):
                    break
        elif "parts" in spec:
            value = [self(s, ctx) for s in spec["parts"]]
        elif "score" in spec:
            value = self._score(spec, ctx)
        else:
            value = self._path(spec["path"], ctx)
        for name in spec.get("then", ()):
            value = self.transform(name, value)
        return value

    def _path(self, expr: str, ctx: dict[str, Any]) -> Any:
        compiled = self._compiled.get(expr) or self._compiled.setdefault(expr, jmespath.compile(expr))
        return compiled.search(ctx)

    def _score(self, spec: dict, ctx: dict[str, Any]) -> float:
        total = 0.0
        for term in spec["score"]:
            x = self({k: v for k, v in term.items() if k in ("path", "then")}, ctx) or 0
            if "log" in term:
                f = math.log1p(x) / math.log1p(term["log"])
            elif "linear" in term:
                f = x / term["linear"]
            else:
                f = float(bool(x))
            total += term.get("weight", 1.0) * (min(1.0, f) if spec.get("clip", True) else f)
        return round(total, spec.get("round", 4))

    def transform(self, name: str, value: Any) -> Any:
        op, _, arg = name.partition(":")
        if op in _LIST_OPS:
            return _LIST_OPS[op](value, arg)
        if op == "place":
            return self.names.place_tags(*(value if isinstance(value, list) else [value]))
        if op == "name":
            rules = self.names.normalizer(arg)
            return _each(value, lambda v: rules.normalize(v) if isinstance(v, str) else v)
        if op == "classify":
            rules = self.classifiers[arg]
            return _each(value, lambda v: _classify(rules, v))
        if op not in _SCALAR_OPS:
            raise ValueError(f"unknown transform {name!r}")
        return _each(value, lambda v: _SCALAR_OPS[op](v, arg))


def _copy(v: Any) -> Any:
    return list(v) if isinstance(v, list) else v


def _each(value: Any, f: Callable[[Any], Any]) -> Any:
    return [f(v) for v in value] if isinstance(value, list) else f(value)


def _classify(rules: list[tuple[tuple[str, ...], str]], text: Any) -> str | None:
    t = padded(text or "")
    return next((value for words, value in rules if any(f" {w} " in t for w in words)), None)


def _split(v: Any, arg: str) -> Any:
    if not v:
        return v
    sep, _, index = arg.rpartition(":")
    return str(v).split(sep)[int(index)]


_SCALAR_OPS: dict[str, Callable[[Any, str], Any]] = {
    "int": lambda v, _: _int(v),
    "float": lambda v, _: _float(v),
    "str": lambda v, _: None if v is None else str(v),
    "fold": lambda v, _: fold(v) if isinstance(v, str) else v,
    "padded": lambda v, _: padded(v),
    "lower": lambda v, _: v.lower() if isinstance(v, str) else v,
    "strip": lambda v, _: v.strip() if isinstance(v, str) else v,
    "rstrip": lambda v, arg: v.rstrip(arg) if isinstance(v, str) else v,
    "split": _split,
    "prefix": lambda v, arg: f"{arg}{v}" if v else None,
    "truncate": lambda v, arg: (v or "")[: int(arg)],
    "nonzero": lambda v, _: v or None,
}

_LIST_OPS: dict[str, Callable[[Any, str], Any]] = {
    "bool": lambda v, _: bool(v),
    "flatten": lambda v, _: [x for item in v or [] for x in (item if isinstance(item, list) else [item])],
    "strings": lambda v, _: [x for x in v or [] if isinstance(x, str)],
    "nonempty": lambda v, _: [x for x in v if x] if isinstance(v, list) else (v or None),
    "unique": lambda v, _: list(dict.fromkeys(v or [])),
    "sorted": lambda v, _: sorted(v or []),
    "first": lambda v, arg: (v or [])[: int(arg)],
    "sum": lambda v, _: sum(x or 0 for x in v or []),
    "max": lambda v, _: max((x for x in v or [] if x is not None), default=None),
    # Sorted by an integer field; records without it go last.
    "sort_by": lambda v, arg: sorted(v or [], key=lambda e: _int(e.get(arg)) or 99),
}


# ---------------------------------------------------------------- records

def _props(values: Values, specs: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
    """Properties in declaration order; each can read the ones before it as ``_row``."""
    row: dict[str, Any] = {}
    ctx["_row"] = row
    for name, spec in specs.items():
        row[name] = values(spec, ctx)
    return row


class Mapper:
    def __init__(self, config: dict[str, Any], names: Names):
        classifiers = {name: [(tuple(r["words"]), r["value"]) for r in c["rules"]]
                       for name, c in config.get("classifiers", {}).items()}
        self.values = Values(names, classifiers)
        self.config = config

    def load(self, data_dir: Path, keys: dict[str, str]) -> GraphData:
        """Map every source. ``keys`` gives each node type's key property."""
        data = GraphData()
        for source in self.config.get("sources", ()):
            self._source(source, data_dir, keys, data)
        for spec in self.config.get("chunks", ()):
            for row in data.nodes.get(spec["node"], {}).values():
                self._chunk(spec, {"_row": row}, data)
        return data

    def _source(self, source: dict, data_dir: Path, keys: dict[str, str], data: GraphData) -> None:
        node_type = source["node"]
        nodes = data.nodes.setdefault(node_type, {})
        dedupe = source.get("dedupe")
        first_for: dict[Any, dict] = {}
        for record in iter_jsonl(data_dir, source["files"]):
            ctx = dict(record)
            for name, spec in source.get("let", {}).items():
                ctx[name] = self.values(spec, ctx)
            row = _props(self.values, source["properties"], ctx)
            if dedupe:
                seen = self.values(dedupe["key"], ctx)
                if seen and seen in first_for:
                    first_for[seen][dedupe["into"]].append(row[keys[node_type]])
                    continue
            for rel in source.get("relationships", ()):
                self._relationship(rel, ctx, row, keys, data)
            if dedupe and seen:
                first_for[seen] = row
            nodes[row[keys[node_type]]] = row
            for spec in source.get("chunks", ()):
                self._chunk(spec, {**ctx, "_row": row}, data)

    def _relationship(self, rel: dict, ctx: dict, owner: dict, keys: dict[str, str], data: GraphData) -> None:
        name = rel["relationship"]
        rows = data.links.setdefault(name, [])
        far_type = rel.get("far_node") or self.config["_targets"][name]
        far_nodes = data.nodes.setdefault(far_type, {})
        owner_key = owner[keys[self.config["_sources"][name]]]
        for element in self.values(rel["each"], ctx) or []:
            ectx: dict[str, Any] = {**element, "_owner": owner}
            to = self.values(rel["to"], ectx)
            if to is None:
                continue
            ectx["_to"] = to
            far = far_nodes.get(to)
            if far is None:
                if "create_far" in rel:
                    far = far_nodes[to] = _props(self.values, rel["create_far"], dict(ectx))
            else:
                for prop, spec in rel.get("add_to_far", {}).items():
                    v = self.values(spec, ectx)
                    if v is not None and v not in far[prop]:
                        far[prop].append(v)
            ectx["_far"] = far or {}
            row = _props(self.values, rel.get("properties", {}), ectx)
            rows.append({"_from": owner_key, "_to": to, **row})
            ectx["_index"] = len(rows)
            ectx["_row"] = row
            for spec in rel.get("chunks", ()):
                self._chunk(spec, {**ectx, "_to": to}, data)

    def _chunk(self, spec: dict, ctx: dict, data: GraphData) -> None:
        if "when" in spec and _empty(self.values(spec["when"], ctx)):
            return
        if "join" in spec:
            parts = [self.values(p, ctx) for p in spec["parts"]]
            text = spec["join"].join(str(p) for p in parts if not _empty(p))
        else:
            from ..cards import render

            fields = {k: self.values(v, ctx) for k, v in spec.get("fields", {}).items()}
            text = render(spec["text"], fields).strip()
        row = {k: self.values(v, ctx) for k, v in spec.get("columns", {}).items()}
        data.chunks.setdefault(spec["collection"], []).append({**row, "text": text})


def load_graph_data(config: dict[str, Any], names: Names, data_dir: Path, model) -> GraphData:
    """Map the raw files in ``data_dir`` with ``config`` (a parsed ingest.toml) onto ``model``'s types."""
    config = {**config,
              "_targets": {name: r.target for name, r in model.relationships.items()},
              "_sources": {name: r.source for name, r in model.relationships.items()}}
    return Mapper(config, names).load(data_dir, {name: n.key for name, n in model.nodes.items()})
