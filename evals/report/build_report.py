"""Build report.html from results.json (score.py), latency_mac.json and losses.json.

  python evals/report/build_report.py   # writes evals/report/report.html
"""

import html
import json
from pathlib import Path

from collect import SETS, load_jsonl

HERE = Path(__file__).parent
CONFIGS = [("bm25", "BM25 baseline"), ("rerank-off", "Main, reranker off"), ("main", "Main (rerank-3-lite)"),
           ("rerank-2.5", "Main + rerank-2.5")]
COLS = ["P@5", "R@5", "P@10", "R@10", "Pmin@10", "P@20", "R@20", "Pmin@20"]
COL_LABEL = {c: c.replace("Pmin@", "P@min(k,n) k=") for c in COLS}
COL_LABEL.update({"Pmin@10": "P@min(10,n)", "Pmin@20": "P@min(20,n)"})
esc = html.escape


def fmt(v):
    return "–" if v is None else f"{v:.3f}".lstrip("0") if v < 1 else f"{v:.2f}"


def cell(v, best=False):
    if v is None:
        return '<td class="num muted">–</td>'
    return (f'<td class="num{" best" if best else ""}"><span class="bar" style="--w:{v * 100:.1f}%"></span>'
            f'<span class="v">{fmt(v)}</span></td>')


def config_table(summary: dict, set_name: str, group: str, cols=COLS) -> str:
    rows = []
    vals = {c: [summary.get(f"{k}/{set_name}", {}).get(group, {}).get(c) for k, _ in CONFIGS] for c in cols}
    for i, (key, label) in enumerate(CONFIGS):
        s = summary.get(f"{key}/{set_name}", {}).get(group)
        if not s:
            continue
        tds = "".join(cell(s.get(c), best=(s.get(c) is not None and s.get(c) == max(v for v in vals[c] if v is not None)))
                      for c in cols)
        cls = ' class="head-row"' if key == "main" else ""
        rows.append(f"<tr{cls}><th scope=row>{esc(label)}</th><td class=num>{s['n']}</td>{tds}</tr>")
    head = "".join(f"<th class=num>{esc(COL_LABEL[c])}</th>" for c in cols)
    return (f'<div class="tbl"><table><thead><tr><th>Config</th><th class=num>n</th>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def slice_table(summary: dict, set_name: str, config: str, groups: list[tuple[str, str]], cols=COLS) -> str:
    rows = []
    s_all = summary[f"{config}/{set_name}"]
    base = summary.get(f"bm25/{set_name}", {})
    for g, label in groups:
        s = s_all.get(g)
        if not s:
            continue
        b = base.get(g, {})
        tds = "".join(cell(s.get(c)) for c in cols)
        bm = fmt(b.get("Pmin@10")) if b.get("Pmin@10") is not None else "–"
        rows.append(f"<tr><th scope=row>{esc(label)}</th><td class=num>{s['n']}</td>{tds}<td class='num muted'>{bm}</td></tr>")
    head = "".join(f"<th class=num>{esc(COL_LABEL[c])}</th>" for c in cols)
    return (f'<div class="tbl"><table><thead><tr><th>Slice</th><th class=num>n</th>{head}'
            f'<th class=num>BM25 P@min(10,n)</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def latency_chart(arms: list[dict]) -> str:
    """Two panels side by side: R@20 and P@min against uncached p90, one dot per arm, 1 s line."""
    W, H, L, R, T, B = 360, 250, 46, 16, 14, 40
    x0, x1 = 940, 1130

    def panel(metric, y0, y1, title, pid):
        sx = lambda v: L + (v - x0) / (x1 - x0) * (W - L - R)
        sy = lambda v: T + (1 - (v - y0) / (y1 - y0)) * (H - T - B)
        g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)} against uncached p90 latency" class="chart">']
        for xv in range(950, 1131, 50):
            g.append(f'<line x1="{sx(xv):.1f}" x2="{sx(xv):.1f}" y1="{T}" y2="{H - B}" class="grid"/>'
                     f'<text x="{sx(xv):.1f}" y="{H - B + 16}" class="tick" text-anchor="middle">{xv}</text>')
        steps = 4
        for i in range(steps + 1):
            yv = y0 + (y1 - y0) * i / steps
            g.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(yv):.1f}" y2="{sy(yv):.1f}" class="grid"/>'
                     f'<text x="{L - 6}" y="{sy(yv) + 4:.1f}" class="tick" text-anchor="end">{yv:.3f}</text>')
        g.append(f'<line x1="{sx(1000):.1f}" x2="{sx(1000):.1f}" y1="{T}" y2="{H - B}" class="budget"/>'
                 f'<text x="{sx(1000) + 4:.1f}" y="{T + 10}" class="tick">1 s target</text>')
        g.append(f'<text x="{(L + W - R) / 2:.0f}" y="{H - 6}" class="axis" text-anchor="middle">uncached p90 (ms)</text>')
        short = {"main": "main", "pr28": "PR 28", "rr25-d20": "2.5 d20", "rr25-d30": "2.5 d30"}
        offs = {"main": (-8, -10, "end"), "pr28": (8, 14, "start"), "rr25-d20": (0, -12, "middle"), "rr25-d30": (-6, 16, "end")}
        for a in arms:
            v = a[metric]
            cx, cy = sx(a["p90"]), sy(v)
            cls = "dot head" if a.get("headline") else "dot"
            tip = f"{a['name']}: {metric} {v:.3f}, p50/p90/p95 {a['p50']}/{a['p90']}/{a['p95']} ms, {a['over_1s']} of 85 over 1 s"
            dx, dy, anchor = offs.get(a["key"], (8, -8, "start"))
            g.append(f'<g class="pt" tabindex="0" data-tip="{esc(tip)}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="14" class="hit"/>'
                     f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" class="{cls}"/></g>'
                     f'<text x="{cx + dx:.1f}" y="{cy + dy:.1f}" class="lbl" text-anchor="{anchor}">{short[a["key"]]}</text>')
        g.append("</svg>")
        return f'<figure class="panel"><figcaption>{esc(title)}</figcaption>{"".join(g)}</figure>'

    return ('<div class="panels">' + panel("R@20", 0.330, 0.370, "Recall@20 vs p90", "r")
            + panel("Pmin", 0.510, 0.530, "P@min(10,n) vs p90", "p") + "</div>")


def loss_cards(losses: list[dict]) -> str:
    aliases = json.load(open(HERE.parent / "sets" / "person_aliases.json"))
    cards = []
    for loss in losses:
        qs = {q["query_id"]: q for q in load_jsonl(SETS[loss["set"]])}
        runs = {r["query_id"]: r for r in load_jsonl(HERE / "runs" / f"main.{loss['set']}.jsonl")}
        q, r = qs[loss["id"]], runs[loss["id"]]
        rel = set(q["relevant_ids"])
        items = []
        for it in r["results"][:5]:
            ok = it["type"] == q["entity_type"] and aliases.get(it["id"], it["id"]) in rel
            desc = " · ".join(x for x in [it.get("title"), it.get("company")] if x)
            items.append(f'<li class="{"ok" if ok else "no"}"><span class="mark" aria-label="{"relevant" if ok else "not relevant"}">'
                         f'{"✓" if ok else "✗"}</span><span>{esc(it.get("name") or it["id"])}'
                         f'{f" <span class=muted>· {esc(desc)}</span>" if desc else ""}</span></li>')
        if not items:
            items.append('<li class="empty">No results returned</li>')
        n = len(rel)
        hits10 = sum(1 for it in r["results"][:10] if aliases.get(it["id"], it["id"]) in rel)
        cards.append(
            f'<article class="loss"><header><span class="chip">{esc(loss["cause"])}</span>'
            f'<span class="setname">{"Multi-hop" if loss["set"] == "multihop" else "Synthetic v2"} · {esc(q.get("template") or "")}</span></header>'
            f'<h3>“{esc(q["query"])}”</h3>'
            f'<p class="meta">{n} true answer{"s" if n != 1 else ""} · {hits10} in the top 10 · route <code>{esc(str(r.get("route")))}</code></p>'
            f'<ol class="top">{"".join(items)}</ol><p class="why">{esc(loss["why"])}</p></article>')
    return "".join(cards)


def main():
    res = json.load(open(HERE / "results.json"))["summary"]
    lat = json.load(open(HERE / "latency_mac.json"))
    losses = json.load(open(HERE / "losses.json"))
    syn_main = res["main/synthetic"]["heldout/ALL (labelled)"]
    syn_bm = res["bm25/synthetic"]["heldout/ALL (labelled)"]
    mh_main = res["main/multihop"]["heldout/ALL"]
    mh_bm = res["bm25/multihop"]["heldout/ALL"]
    head = next(a for a in lat["arms"] if a.get("headline"))
    syn_groups = [("heldout/ALL (labelled)", "All labelled"), ("heldout/graph", "Graph (employer, school)"),
                  ("heldout/text", "Text (role, sector, size)"), ("heldout/hybrid", "Hybrid (role + relation)"),
                  ("heldout/person", "People queries"), ("heldout/company", "Company queries")]
    mh_groups = [("heldout/ALL", "All")] + [(f"heldout/{t}", t.replace("_", " ")) for t in
                 ["companies_exec_school", "companies_staff_school_and_ex", "people_at_alumni_founded",
                  "execs_at_alumni_founded", "companies_alumni_founded", "people_alongside_ex"]]
    broad = {k: res[f"{k}/synthetic"]["heldout/broad (precision only)"] for k, _ in CONFIGS}
    noans = {k: res[f"{k}/synthetic"]["heldout/no_answer"] for k, _ in CONFIGS}
    lat_rows = "".join(
        f'<tr{" class=head-row" if a.get("headline") else ""}><th scope=row>{esc(a["name"])}</th>'
        f'<td class=num>{fmt(a["Pmin"])}</td><td class=num>{fmt(a["P@10"])}</td><td class=num>{fmt(a["R@10"])}</td>'
        f'<td class=num>{fmt(a["R@20"])}</td><td class=num>{a["empty"] * 100:.1f}%</td>'
        f'<td class=num>{a["p50"]}</td><td class=num>{a["p90"]}</td><td class=num>{a["p95"]}</td>'
        f'<td class=num>{a["over_1s"]}</td><td class=num>{a["rerank_p50"]} / {a["rerank_p95"]}</td></tr>'
        for a in lat["arms"])
    broad_rows = "".join(
        f'<tr><th scope=row>{esc(label)}</th><td class=num>{fmt(broad[k].get("P@10"))}</td>'
        f'<td class=num>{fmt(broad[k].get("P@20"))}</td><td class=num>{broad[k].get("judged@10", 0) * 100:.0f}%</td>'
        f'<td class=num>{noans[k]["correctly_empty"] * 100:.0f}%</td></tr>' for k, label in CONFIGS)

    page = TEMPLATE
    subs = {
        "SYN_P10": fmt(syn_main["P@10"]), "SYN_R10": fmt(syn_main["R@10"]), "SYN_PMIN": fmt(syn_main["Pmin@10"]),
        "SYN_R20": fmt(syn_main["R@20"]), "SYN_BM_P10": fmt(syn_bm["P@10"]), "SYN_BM_R10": fmt(syn_bm["R@10"]),
        "SYN_BM_PMIN": fmt(syn_bm["Pmin@10"]), "SYN_CR10": fmt(syn_main["CR@10"]), "SYN_BM_CR10": fmt(syn_bm["CR@10"]),
        "MH_PMIN": fmt(mh_main["Pmin@10"]), "MH_R10": fmt(mh_main["R@10"]), "MH_BM_PMIN": fmt(mh_bm["Pmin@10"]),
        "LAT_P50": str(head["p50"]), "LAT_P90": str(head["p90"]), "LAT_OVER": str(head["over_1s"]),
        "LAT_PMIN": fmt(head["Pmin"]), "LAT_R20": fmt(head["R@20"]),
        "CHART": latency_chart(lat["arms"]), "LAT_ROWS": lat_rows,
        "SYN_CONFIGS": config_table(res, "synthetic", "heldout/ALL (labelled)"),
        "SYN_SLICES": slice_table(res, "synthetic", "main", syn_groups),
        "MH_CONFIGS": config_table(res, "multihop", "heldout/ALL"),
        "MH_SLICES": slice_table(res, "multihop", "main", mh_groups),
        "BROAD_ROWS": broad_rows, "LOSSES": loss_cards(losses),
    }
    for k, v in subs.items():
        page = page.replace("{{" + k + "}}", v)
    (HERE / "report.html").write_text(page)
    print("wrote", HERE / "report.html")


TEMPLATE = (HERE / "report_template.html").read_text() if (HERE / "report_template.html").exists() else ""

if __name__ == "__main__":
    main()
