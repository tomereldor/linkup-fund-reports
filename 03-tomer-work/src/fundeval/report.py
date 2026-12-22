"""records.jsonl -> results.csv (rows), summary.csv (per arm) and results.html. Stdlib only."""
from __future__ import annotations

import csv
import html
import json
import math
import random
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean

from .config import load_dev_ids
from .schema import UNSCORED, load_queries


def load_records(run_dir: Path) -> list[dict]:
    rows = _read_jsonl(Path(run_dir) / "records.jsonl")
    for r in rows:  # records graded before `incomplete` existed: parsed, facts missing, nothing contradicted
        if r["grade"] == "incorrect" and r.get("must_include_hits") and not r.get("contradiction"):
            r["grade"] = "incomplete"
    return rows


def load_planted(run_dir: Path) -> list[dict]:
    """Judged planted answers: they count in judge-vs-human agreement, never in a vendor table."""
    p = Path(run_dir) / "planted.jsonl"
    return _read_jsonl(p) if p.exists() else []


def _read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def annotate(rows: list[dict], no_gold: set[str], dev: set[str]) -> None:
    """Adds split, unresolved, from_memory and penalized to every row.

    Unresolved = no checked reference answer (missing, or still `draft`), either in the dataset now or when
    the row was judged.
    """
    unresolved = no_gold | {r["query_id"] for r in rows
                            if (r["needs_human"] and r.get("must_include_hits")) or r.get("gold_status") == "draft"}
    memory = {r["query_id"]: r["grade"] == "correct" for r in rows
              if r["provider"] == "no-search" and r["grade"] not in UNSCORED}
    for r in rows:
        r["split"] = "dev" if r["query_id"] in dev else "test"
        r["unresolved"] = r["query_id"] in unresolved
        r["from_memory"] = memory.get(r["query_id"])
        r["penalized"] = {"correct": 1, "incorrect": -1}.get(r["grade"], 0)


def load_latency(run_dir: Path) -> dict[str, list[float]]:
    p = Path(run_dir) / "latency" / "latency.jsonl"
    out: dict[str, list[float]] = defaultdict(list)
    for r in _read_jsonl(p) if p.exists() else []:
        if not r["error"]:
            out[r["provider"]].append(r["latency_ms"])
    return out


def pctl(values: list[float], q: float) -> float | None:
    v = sorted(x for x in values if x is not None)
    if not v:
        return None
    k = (len(v) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return v[lo] if lo == hi else v[lo] + (v[hi] - v[lo]) * (k - lo)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def summarize(rows: list[dict], latency: list[float] | None = None) -> dict:
    """latency: search times from the latency pass; without them the eval run's own times are used.

    UNSCORED rows are counted and then dropped: every other number is over the n rows that got a verdict.
    """
    judge_errors = sum(r["grade"] == "judge_error" for r in rows)
    harness_errors = sum(r["grade"] == "harness_error" for r in rows)
    rows = [r for r in rows if r["grade"] not in UNSCORED]
    n = len(rows)
    c = sum(r["grade"] == "correct" for r in rows)
    inc = sum(r["grade"] == "incorrect" for r in rows)
    part = sum(r["grade"] == "incomplete" for r in rows)
    na = sum(r["grade"] == "not_attempted" for r in rows)
    err = sum(r["grade"] == "error" for r in rows)
    attempted = c + inc  # METHOD's definition: an incomplete answer states nothing false, so it is in neither
    acc = c / n if n else None
    cga = c / attempted if attempted else 0.0
    f = None if not n else 2 * acc * cga / (acc + cga) if (acc + cga) else 0.0
    sqs = [r["source_quality"] for r in rows if r.get("source_quality") is not None]
    cost = sum(r.get("total_cost_usd") or 0.0 for r in rows)
    lo, hi = wilson(c, n) if n else (None, None)
    done = [r for r in rows if r["grade"] != "error"]  # a failed call has no latency
    search = latency or [r["retrieval_latency_ms"] for r in done if r["retrieval_latency_ms"]]
    return {
        "n": n, "correct": c, "incomplete": part, "incorrect": inc, "not_attempted": na, "errors": err,
        "accuracy": acc, "acc_ci_low": lo, "acc_ci_high": hi,
        "wrong_rate": inc / n if n else None, "penalized": (c - inc) / n if n else None,
        "judge_errors": judge_errors, "harness_errors": harness_errors,
        "correct_given_attempted": cga, "f_score": f,
        "freshness_ok": (sum(bool(r["freshness_ok"]) for r in rows) / n) if n else None,
        "source_quality": mean(sqs) if sqs else None,
        "cited_share": (sum(bool(r.get("n_cited")) for r in done) / len(done)) if done else None,
        "needs_human": sum(bool(r["needs_human"]) for r in rows),
        "p50_latency_ms": pctl([r["total_latency_ms"] for r in done], 0.5),
        "p95_latency_ms": pctl([r["total_latency_ms"] for r in done], 0.95),
        "p50_search_ms": pctl(search, 0.5), "p95_search_ms": pctl(search, 0.95),
        "latency_source": ("latency pass" if latency else "eval run") if search else "",
        "usd_per_query": cost / n if n else None,
        "usd_per_correct": (cost / c) if c else None,
        "retrieval_usd_per_query": (sum(r.get("retrieval_cost_usd") or 0 for r in rows) / n) if n else None,
        "judge_usd_total": sum(r.get("judge_cost_usd") or 0 for r in rows),
    }


def by(rows: list[dict], *keys: str) -> dict[tuple, list[dict]]:
    g: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        g[tuple(r[k] for k in keys)].append(r)
    return g


@lru_cache(maxsize=None)
def _boot_ci(n: int, a_only: int, b_only: int, seed: int, iters: int) -> tuple[float, float]:
    d = [1] * a_only + [-1] * b_only + [0] * (n - a_only - b_only)
    rng = random.Random(seed)
    boots = sorted(sum(rng.choices(d, k=n)) / n for _ in range(iters))
    return boots[int(0.025 * iters)], boots[int(0.975 * iters)]


def mcnemar_p(a_only: int, b_only: int) -> float:
    """Exact two-sided McNemar test: a binomial test on the queries only one side got right."""
    n = a_only + b_only
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(a_only, b_only) + 1)) / 2 ** n)


def holm(ps: list[float]) -> list[float]:
    out, worst = [0.0] * len(ps), 0.0
    for rank, i in enumerate(sorted(range(len(ps)), key=ps.__getitem__)):
        worst = max(worst, min(1.0, ps[i] * (len(ps) - rank)))
        out[i] = worst
    return out


def paired(rows: list[dict], a: str, b: str, seed: int = 0, iters: int = 10_000, grade: str = "correct") -> dict:
    """Paired comparison on shared queries of the share graded `grade`: diff, bootstrap 95% CI, exact McNemar p."""
    rows = [r for r in rows if r["grade"] not in UNSCORED]
    ga = {r["query_id"]: r["grade"] == grade for r in rows if r["provider"] == a}
    gb = {r["query_id"]: r["grade"] == grade for r in rows if r["provider"] == b}
    ids = sorted(set(ga) & set(gb))
    if not ids:
        return {"n": 0}
    d = [int(ga[i]) - int(gb[i]) for i in ids]
    a_only, b_only = d.count(1), d.count(-1)
    lo, hi = _boot_ci(len(d), a_only, b_only, seed, iters)
    return {"n": len(ids), "diff": mean(d), "ci_low": lo, "ci_high": hi,
            "a_only": a_only, "b_only": b_only, "p": mcnemar_p(a_only, b_only)}


PRIMARY = [("linkup-standard", b) for b in ("perplexity-search", "parallel-basic", "serper")]
ROUTED_DEFAULT = {"linkup-routed": "linkup-standard", "perplexity-routed": "perplexity-search",
                  "parallel-routed": "parallel-basic"}


def comparisons(rows: list[dict], primary: bool) -> tuple[list[dict], list[dict]]:
    """(primary family with Holm-adjusted p, exploratory rest). primary=False puts every pair in the rest."""
    track = {r["provider"]: r["track"] for r in rows}
    real = sorted(p for p in track if not p.startswith("mock"))
    base = "serper" if "serper" in track else "mock-noisy"
    pairs = [("Linkup vs rival", a, b) for a in real for b in real
             if a.startswith("linkup") and not b.startswith("linkup") and track[a] == track[b]]
    pairs += [("Routed vs default", a, b) for a, b in ROUTED_DEFAULT.items()]
    pairs += [(f"Paired vs baseline ({base})", p, base) for p in sorted(track)
              if p != base and track[p] == track.get(base) and not (base == "serper" and p.startswith(("linkup", "mock")))]
    done = [{"group": g, "a": a, "b": b, **d} for g, a, b in pairs if (d := paired(rows, a, b))["n"]]
    first = [d for d in done if primary and d["group"] == "Linkup vs rival" and (d["a"], d["b"]) in PRIMARY]
    _adjust(first)
    return first, [d for d in done if d not in first]


def _adjust(family: list[dict]) -> None:
    """Holm over the 3 registered comparisons, run or not: a missing one counts as p = 1."""
    for d, p in zip(family, holm([d["p"] for d in family] + [1.0] * (len(PRIMARY) - len(family)))):
        d["p_holm"] = p


def false_claims(rows: list[dict]) -> list[dict]:
    """Secondary family: false-claim rate (incorrect / all) on the primary comparison's pairs and rows."""
    family = [{"a": a, "b": b, **d} for a, b in PRIMARY if (d := paired(rows, a, b, grade="incorrect"))["n"]]
    _adjust(family)
    return family


def human_agreement(rows: list[dict], labels_csv: Path) -> dict | None:
    """labels/human.csv: provider,query_id,grade (one of schema.GRADES)."""
    p = Path(labels_csv)
    if not p.exists():
        return None
    with open(p, newline="", encoding="utf-8-sig") as f:
        labelled = list(csv.DictReader(f))
    if labelled and not labelled[0].get("answer_sha"):
        raise SystemExit(f"{p}: no answer_sha column, so the labels cannot be tied to the answers they graded. "
                         "Rebuild it with scripts/import_labels.py")
    human = {(r["provider"], r["query_id"], r["answer_sha"]): r["grade"].strip().lower() for r in labelled}
    from .labels import answer_sha  # labels imports report, so import here
    keyed = [((r["provider"], r["query_id"], answer_sha(r.get("answer", ""))), r) for r in rows
             if r["grade"] not in ("error", *UNSCORED)]
    pairs = [(r["grade"], human[k]) for k, r in keyed if k in human]
    if not pairs:
        return {"n": 0}
    n = len(pairs)
    po = sum(j == h for j, h in pairs) / n
    cats = {c for pr in pairs for c in pr}
    pe = sum((sum(j == c for j, _ in pairs) / n) * (sum(h == c for _, h in pairs) / n) for c in cats)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    n_planted = sum(1 for k, r in keyed if r["provider"] == "planted" and k in human)
    return {"n": n, "agreement": po, "cohen_kappa": kappa, **({"n_planted": n_planted} if n_planted else {})}


# ------------------------------------------------------------------ writers
CSV_FIELDS = ["provider", "track", "query_id", "team", "query_type", "freshness", "gold_status", "trap",
              "split", "unresolved", "from_memory", "grade", "penalized", "freshness_ok", "source_quality", "needs_human", "router_latency_ms", "retrieval_latency_ms",
              "answer_latency_ms", "total_latency_ms", "router_cost_usd", "retrieval_cost_usd", "answer_cost_usd",
              "total_cost_usd", "judge_cost_usd", "n_results", "n_cited", "router_intent", "router_fallback",
              "router_dropped", "error", "rationale", "answer",
              "cited_urls"]


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            r = dict(r)
            r["cited_urls"] = " ".join(r.get("cited_urls") or [])
            w.writerow(r)


def write_summary(tables: dict[str, dict[str, dict]], path: Path, secondary: list[dict] = ()) -> None:
    """One row per arm and row set, then one per secondary (false-claim rate) comparison."""
    out = [{"rows": t, "provider": p, **s} for t, summ in tables.items() for p, s in sorted(summ.items())]
    out += [{"rows": "secondary: false-claim rate", "provider": d["a"], "compared_to": d["b"], "n": d["n"],
             "false_claim_diff": d["diff"], "ci_low": d["ci_low"], "ci_high": d["ci_high"], "only_a_false": d["a_only"],
             "only_b_false": d["b_only"], "mcnemar_p": d["p"], "holm_p": d["p_holm"]} for d in secondary]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in out for k in r)) or ["rows"])
        w.writeheader()
        w.writerows(out)


def _fmt(v, kind="pct"):
    if v is None:
        return "–"
    if kind == "pct":
        return f"{100 * v:.0f}%"
    if kind == "ms":
        return f"{v:,.0f}"
    if kind == "usd":
        return f"${v:.4f}"
    return html.escape(str(v))


def _share(s: dict, key: str) -> float | None:
    return s[key] / s["n"] if s["n"] else None


def _signed(v: float | None) -> str:
    return "–" if v is None else f"{v:+.2f}"


def _left_out(rows: list[dict]) -> str:
    """Every row with no verdict, named, so a reader can see what each rate does not cover."""
    out = sorted((r for r in rows if r["grade"] in UNSCORED), key=lambda r: (r["provider"], r["query_id"]))
    if not out:
        return ""
    body = "".join(f"<tr><td>{html.escape(r['provider'])}</td><td>{html.escape(r['query_id'])}</td>"
                   f"<td>{r['grade']}</td><td>{html.escape(r.get('rationale') or '')}</td></tr>" for r in out)
    return ("<h2>Left out of every rate</h2><p class=\"note\">Our side failed on these rows, so they say nothing "
            "about the vendor. A rerun retries them.</p><table><tr><th>provider</th><th>query</th><th>grade</th>"
            f"<th>why</th></tr>{body}</table>")


def _heat(v):
    if v is None:
        return ""
    g = int(80 + 150 * v)
    return f' style="background:rgb({255 - g // 2},{g + 25 if g < 230 else 255},{200 - g // 3})"'


def _pivot(rows: list[dict], key: str, providers: list[str]) -> str:
    vals = sorted({r[key] for r in rows})
    g = by(rows, "provider", key)
    h = [f"<table><tr><th>provider</th>" + "".join(f"<th>{html.escape(v)}</th>" for v in vals) + "</tr>"]
    for p in providers:
        cells = []
        for v in vals:
            s = summarize(g.get((p, v), []))
            cells.append(f"<td{_heat(s['accuracy'])}>{_fmt(s['accuracy'])} <small>n={s['n']}</small></td>")
        h.append(f"<tr><td>{html.escape(p)}</td>{''.join(cells)}</tr>")
    h.append("</table>")
    return "\n".join(h)


def _order(rows: list[dict]) -> list[str]:
    return [p for _, p in sorted({(r["track"], r["provider"]) for r in rows})]


def _overall(rows: list[dict], summ: dict[str, dict]) -> str:
    track = {r["provider"]: r["track"] for r in rows}
    h = ["<table><tr><th>provider</th><th>track</th><th>n</th><th>accuracy (95% CI)</th><th>wrong answers</th>"
         "<th>penalized score</th><th>incomplete</th><th>not attempted</th><th>vendor errors</th><th>judge errors</th><th>harness errors</th><th>correct | attempted</th>"
         "<th>F</th><th>freshness ok</th><th>source quality</th><th>answers with citations</th><th>needs human</th>"
         "<th>search p50 ms</th><th>search p95 ms</th><th>search time from</th><th>total p50 ms</th>"
         "<th>total p95 ms</th><th>$ / query</th><th>$ / correct</th></tr>"]
    for p in _order(rows):
        s = summ[p]
        h.append(
            f"<tr><td><b>{html.escape(p)}</b></td><td>{track[p]}</td><td>{s['n']}</td>"
            f"<td{_heat(s['accuracy'])}>{_fmt(s['accuracy'])} <small>({_fmt(s['acc_ci_low'])}–{_fmt(s['acc_ci_high'])})</small></td>"
            f"<td>{_fmt(s['wrong_rate'])}</td><td>{_signed(s['penalized'])}</td><td>{_fmt(_share(s, 'incomplete'))}</td>"
            f"<td>{_fmt(_share(s, 'not_attempted'))}</td><td>{s['errors']}</td><td>{s['judge_errors']}</td><td>{s['harness_errors']}</td>"
            f"<td>{_fmt(s['correct_given_attempted'])}</td><td>{_fmt(s['f_score'])}</td><td>{_fmt(s['freshness_ok'])}</td>"
            f"<td>{'no citations' if s['source_quality'] is None else _fmt(s['source_quality'])}</td>"
            f"<td>{_fmt(s['cited_share'])}</td><td>{s['needs_human']}</td>"
            f"<td>{_fmt(s['p50_search_ms'], 'ms')}</td><td>{_fmt(s['p95_search_ms'], 'ms')}</td><td>{s['latency_source']}</td>"
            f"<td>{_fmt(s['p50_latency_ms'], 'ms')}</td><td>{_fmt(s['p95_latency_ms'], 'ms')}</td>"
            f"<td>{_fmt(s['usd_per_query'], 'usd')}</td><td>{_fmt(s['usd_per_correct'], 'usd')}</td></tr>")
    return "\n".join(h) + "</table>"


def _p(p: float) -> str:
    return f"{p:.4f}" if p >= 0.0001 else "&lt;0.0001"


def _pairs_table(pairs: list[dict]) -> str:
    adjusted = any("p_holm" in d for d in pairs)
    h = ["<table><tr><th>A</th><th>B</th><th>comparison</th><th>shared n</th><th>accuracy A - B</th>"
         "<th>95% CI (bootstrap)</th><th>only A right</th><th>only B right</th><th>McNemar p</th>"
         + ("<th>Holm p</th>" if adjusted else "") + "<th>reading</th></tr>"]
    for d in pairs:
        clear = d.get("p_holm", d["p"]) < 0.05 and not d["ci_low"] <= 0 <= d["ci_high"]
        reading = f"{d['a'] if d['diff'] > 0 else d['b']} ahead" if clear else "no clear difference"
        h.append(f"<tr><td>{html.escape(d['a'])}</td><td>{html.escape(d['b'])}</td><td>{html.escape(d['group'])}</td>"
                 f"<td>{d['n']}</td><td>{100 * d['diff']:+.0f} pts</td>"
                 f"<td>{100 * d['ci_low']:+.0f} to {100 * d['ci_high']:+.0f}</td><td>{d['a_only']}</td><td>{d['b_only']}</td>"
                 f"<td>{_p(d['p'])}</td>" + (f"<td>{_p(d['p_holm'])}</td>" if adjusted else "") + f"<td>{html.escape(reading)}</td></tr>")
    return "\n".join(h) + "</table>"


def _false_claims_html(rows: list[dict]) -> str:
    family = false_claims(rows)
    missing = [b for a, b in PRIMARY if b not in {d["b"] for d in family}]
    body = ""
    for d in family:
        clear = d["p_holm"] < 0.05 and not d["ci_low"] <= 0 <= d["ci_high"]
        reading = f"{d['a'] if d['diff'] < 0 else d['b']} fewer false claims" if clear else "no clear difference"
        body += (f"<tr><td>{html.escape(d['a'])}</td><td>{html.escape(d['b'])}</td><td>{d['n']}</td>"
                 f"<td>{100 * d['diff']:+.0f} pts</td><td>{100 * d['ci_low']:+.0f} to {100 * d['ci_high']:+.0f}</td>"
                 f"<td>{d['a_only']}</td><td>{d['b_only']}</td><td>{_p(d['p'])}</td><td>{_p(d['p_holm'])}</td>"
                 f"<td>{html.escape(reading)}</td></tr>")
    table = ("<table><tr><th>A</th><th>B</th><th>shared n</th><th>false-claim rate A - B</th><th>95% CI (bootstrap)</th>"
             "<th>only A false</th><th>only B false</th><th>McNemar p</th><th>Holm p</th><th>reading</th></tr>"
             f"{body}</table>")
    return ("<h3>Secondary: false-claim rate</h3><p class=\"note\">Incorrect / all, on the same pairs and queries as "
            "the primary comparison. Lower is better, so a negative difference favours A. p-values Holm-adjusted over "
            f"the {len(PRIMARY)} registered comparisons."
            f"{' Not in this run, counted as p = 1: ' + ', '.join(missing) + '.' if missing else ''}</p>"
            + (table if family else ""))


def _paired_html(rows: list[dict], primary: bool) -> str:
    first, rest = comparisons(rows, primary)
    out = ""
    if primary:
        missing = [b for a, b in PRIMARY if b not in {d["b"] for d in first}]
        out = (f"<h3>Primary comparison: linkup-standard</h3><p class=\"note\">p-values Holm-adjusted over the {len(PRIMARY)} registered "
               f"comparisons.{' Not in this run, counted as p = 1: ' + ', '.join(missing) + '.' if missing else ''}</p>"
               + (_pairs_table(first) if first else "") + _false_claims_html(rows))
    return out + ("<h3>Exploratory</h3><p class=\"note\">Not adjusted for the number of comparisons: a lead here is a "
                  "hint to test, not a finding.</p>" + _pairs_table(rest) if rest else "")


def write_html(sections: dict[str, list[dict]], tables: dict[str, dict[str, dict]], path: Path,
               meta: dict | None = None, agreement: dict | None = None, n_unresolved: int = 0) -> None:
    test, needed, every = sections["test"], sections["search needed"], sections["all"]
    n_q = lambda rows: len({r["query_id"] for r in rows})
    memory = {r["query_id"] for r in test if r["from_memory"]}
    body = f"<h2>Headline: test rows ({n_q(test)} queries, {n_unresolved} unresolved left out)</h2>"
    if test:
        body += _overall(test, tables["test"])
        for title, key in (("query type", "query_type"), ("team", "team"), ("freshness", "freshness")):
            body += f"<h3>Accuracy by {title}</h3>{_pivot(test, key, _order(test))}"
        body += _paired_html(test, primary=True)
    else:
        body += "<p>No test rows in this run.</p>"
    if needed:
        body += (f"<h2>Secondary: test rows that need search ({n_q(needed)} queries)</h2><p class=\"note\">Left out: "
                 f"{len(memory)} queries answerable from memory (the no-search arm got them right): "
                 f"{html.escape(', '.join(sorted(memory)) or 'none')}.</p>" + _overall(needed, tables["search needed"]))
    body += (f"<h2>Secondary: all rows, dev and test ({n_q(every)} queries)</h2>"
             + (_overall(every, tables["all"]) + _paired_html(every, primary=False) if every else "<p>No rows.</p>"))
    body += _left_out(every)
    if agreement:
        planted = f" (incl. {agreement['n_planted']} planted)" if agreement.get("n_planted") else ""
        body += "<h2>Judge vs human</h2>" + (
            f"<p>n={agreement['n']}{planted} · agreement {_fmt(agreement['agreement'])} · Cohen's κ {agreement['cohen_kappa']:.2f}</p>"
            if agreement.get("n") else "<p>labels/human.csv found, but no overlapping rows.</p>")
    m = meta or {}
    st = m.get("settings", {})
    dry = "<p><b>DRY RUN: every vendor call, answer and grade is fake.</b></p>" if m.get("dry_run") else ""
    html_doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Search API eval results</title>
<style>body{{font-family:-apple-system,Helvetica,sans-serif;margin:24px;color:#222}}table{{border-collapse:collapse;margin:8px 0 24px}}
td,th{{border:1px solid #ddd;padding:4px 8px;font-size:13px;text-align:right}}td:first-child,th:first-child{{text-align:left}}
th{{background:#f4f4f4}}small{{color:#666}}.note{{color:#555;font-size:13px;max-width:900px}}</style></head><body>
<h1>Search API eval: results</h1>{dry}
<p class="note">Run date <b>{html.escape(str(st.get('run_date', '?')))}</b> · answerer <b>{html.escape(str(st.get('answer_model', '?')))}</b>
({html.escape(str(m.get('answer_llm', '?')))}) · judge <b>{html.escape(str(st.get('judge_model', '?')))}</b> ({html.escape(str(m.get('judge_llm', '?')))})
· max_results {st.get('max_results', '?')} · content cap {st.get('content_chars', '?')} chars · recency filter {st.get('recency_days')}.
<br>Accuracy = correct / all scored rows (vendor errors count as not correct; our own judge and harness failures are left out and counted). <b>Wrong answers</b> = incorrect / all: the answer states something
false. <b>Incomplete</b> = misses a required fact but states nothing false. <b>Penalized score</b> = (correct - incorrect) / all.
Queries without a reference answer, or with a draft one, are unresolved and in no table. Compare vendors with the paired tables, not by reading two accuracies.
Track A shares one answerer, so its differences are retrieval; Track B is each vendor end to end.
Source quality counts only URLs the answer cites. <b>Search time</b> is the vendor call alone: "latency pass" = one call at a time,
"eval run" = measured under concurrency {st.get('concurrency', '?')}. Total time adds the router and the answerer and always comes from the eval run.
$ / query = router + retrieval + answerer (judge cost excluded). Prices in config/pricing.json are marked verify until checked.</p>
{body}
</body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html_doc, encoding="utf-8")


def build_report(run_dir: Path, out_dir: Path, labels: Path | None = None, queries: Path | None = None) -> dict:
    """Returns {"test" | "search needed" | "all": {provider: summary}}, headline first."""
    rows = load_records(run_dir)
    no_gold = ({q.id for q in load_queries(queries) if q.gold_answer is None or q.gold_status == "draft"}
               if queries else set())
    annotate(rows, no_gold, load_dev_ids())
    every = [r for r in rows if not r["unresolved"]]
    test = [r for r in every if r["split"] == "test"]
    needed = [r for r in test if r["from_memory"] is False and r["provider"] != "no-search"]
    sections = {"test": test, "search needed": needed, "all": every}
    latency = load_latency(run_dir)
    tables = {name: {p: summarize(rr, latency.get(p)) for (p,), rr in by(sec, "provider").items()}
              for name, sec in sections.items()}
    meta_p = Path(run_dir) / "run_meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    agreement = human_agreement(rows + load_planted(run_dir), labels) if labels else None
    write_csv(rows, Path(out_dir) / "results.csv")
    write_summary(tables, Path(out_dir) / "summary.csv", false_claims(test))
    n_unresolved = len({r["query_id"] for r in rows if r["unresolved"] and r["split"] == "test"})
    write_html(sections, tables, Path(out_dir) / "results.html", meta, agreement, n_unresolved)
    return tables
