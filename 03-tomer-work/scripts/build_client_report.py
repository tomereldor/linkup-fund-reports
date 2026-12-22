#!/usr/bin/env python3
"""Build the 22 December customer brief from saved grades only."""
import argparse
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundeval.report import summarize, paired, holm  # noqa: E402

NAMES = {
    "linkup-standard": "Linkup standard", "linkup-fast": "Linkup fast", "linkup-deep": "Linkup deep",
    "parallel-basic": "Parallel basic", "perplexity-search": "Perplexity search", "serper": "Serper (current set-up)",
    "no-search": "No search (model alone)", "linkup-answer-deep": "Linkup answer, deep",
    "linkup-answer-standard": "Linkup answer, standard", "claude-websearch": "Claude native search",
    "sonar-pro": "Perplexity Agent (fast)", "linkup-routed": "Linkup + router", "perplexity-routed": "Perplexity + router",
    "parallel-routed": "Parallel + router",
}
def esc(s):
    return html.escape(str(s))


def load(run_dir):
    dev = set(json.loads((ROOT / "config" / "dev_ids.json").read_text())["dev"])
    qs = {}
    for line in (ROOT / "data" / "queries.jsonl").read_text().splitlines():
        if line.strip():
            q = json.loads(line)
            qs[q["id"]] = q
    test = {i for i, q in qs.items() if i not in dev and q.get("gold_answer") is not None and q["gold_status"] != "draft"}
    recs = {}
    for line in (Path(run_dir) / "records.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["query_id"] in test:
            key = r["provider"], r["query_id"]
            if key in recs or r["grade"] not in {"correct","incomplete","incorrect","not_attempted"}:
                raise ValueError(key)
            recs[key] = r
    return qs, test, recs


EVIDENCE = "https://tomereldor.github.io/linkup-fund-reports/answers.html"
def evidence(i, label):
    return f'<a class="evidence" href="{EVIDENCE}#{i}">{label}</a>'

def table(headers, rows):
    head = "".join(f"<th>{h}</th>" for h in headers)
    def number(x):
        try:
            return float(str(x).split('/')[0].strip('$ s%').replace(',',''))
        except ValueError:
            return 0
    limits = [max([number(row[j]) for row in rows]+[0]) for j in range(len(headers))]
    def cell(j,v):
        h=str(headers[j])
        outcomes={'Correct':'ok','Wrong':'bad','Partial':'part','Declined':'skip'}
        if v in outcomes:
            return f'<td class="out {outcomes[v]}">{v}</td>'
        if limits[j] and h in ('Right','Right / 67','Correct','Wrong','Wrong¹','Declined','News','Changing facts','Current','Authority','p50','p95','API / query','$ / query','Cost / ask¹','$ / 10k','Median'):
            limit={'Right':67,'Right / 67':67,'Correct':67,'News':12,'Changing facts':25,'Current':100,'Authority':100}.get(h,limits[j])
            ink = '#f6cfc6' if h.startswith('Wrong') else '#c6e7d9' if h in ('Right','Correct','Right / 67','News','Changing facts') else '#dce4ef'
            return f'<td class="meter" style="--ink:{ink};--fill:{number(v)/limit:.2%}">{v}</td>'
        return f'<td>{v}</td>'
    body = "".join("<tr>" + "".join(cell(j,v) for j,v in enumerate(row)) + "</tr>" for row in rows)
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def build(run_dir):
    qs, ids, recs = load(run_dir)
    if Path(run_dir).name != "2026-12-22" or len(ids) != 67 or len(recs) != 67 * len(NAMES):
        raise ValueError("This narrative requires the complete 22 December evaluation")
    rows = list(recs.values())
    lk, sp, pp, pa = arms = ["linkup-standard", "serper", "perplexity-search", "parallel-basic"]
    stats = {a: summarize([recs[a, i] for i in sorted(ids)]) for a in NAMES}
    def count(a, subset):
        return sum(recs[a, i]["grade"] == "correct" for i in subset)
    types = [("Multi-step", "multi_hop"), ("Official source", "official_source"),
             ("Regulatory", "regulatory"), ("Entity lookup", "entity_lookup"), ("Fresh news", "fresh_news")]
    fast = {i for i in ids if qs[i]["freshness"] == "fast"}
    def metrics(a):
        s = stats[a]
        return [NAMES[a], s["correct"], s["incorrect"], f'{s["freshness_ok"]:.0%}',
                f'{s["source_quality"]:.0%}' if s["source_quality"] is not None else "n/a",
                f'{s["p50_latency_ms"]/1000:.1f} s', f'{s["p95_latency_ms"]/1000:.1f} s',
                f'${s["usd_per_query"]:.4f}']
    headers = ["Search", "Right", "Wrong", "Current", "Authority", "p50", "p95", "$ / query"]
    comparison = table(headers, [metrics(a) for a in arms])
    other = table(["Other settings"]+headers[1:], [metrics(a) for a in NAMES if a not in arms])
    def tests(grade):
        pairs = [paired(rows, lk, a, grade=grade) for a in arms[1:]]
        adjusted = holm([d["p"] for d in pairs])
        return [(f'{d["diff"]*100:+.0f} ({d["ci_low"]*100:+.0f} to {d["ci_high"]*100:+.0f})',
                 f'{d["a_only"]} vs {d["b_only"]}', "Clear" if p < .05 else "No clear difference")
                for d, p in zip(pairs, adjusted)]
    acc, wrong = tests("correct"), tests("incorrect")
    registered = table(["Other provider", "Accuracy gap (pts)", "Unique correct answers", "Wrong answer gap (pts)", "Accuracy result"],
                       [[NAMES[a], x[0], x[1], y[0], x[2]] for a, x, y in zip(arms[1:], acc, wrong)])
    def example(qid, explanation):
        return f'<article><b>{esc(qs[qid]["query"])}</b><p>{explanation}</p><details><summary>Read the five answers and the reference</summary><p>{esc(qs[qid]["gold_answer"])}</p>' + "".join(
            f'<h3>{NAMES[a]} · {recs[a,qid]["grade"].replace("_"," ")}</h3><div class="quote">{esc(recs[a,qid]["answer"])}</div>'
            for a in [*arms, cl]) + '</details></article>'
    cost = stats[lk]["usd_per_query"]
    extra = (cost-stats[sp]["usd_per_query"])*10000
    gain = stats[lk]["correct"]-stats[sp]["correct"]
    rival = stats[pa]["usd_per_query"]
    stable = {a: summarize([recs[a, i] for i in sorted(ids-fast)]) for a in (lk, pa)}
    def saving(group):
        return 1 - group[lk]["usd_per_correct"] / group[pa]["usd_per_correct"]
    tech = {i for i in ids if qs[i]["team"] == "tech"}
    cl, deep = "claude-websearch", "linkup-answer-deep"
    names = {lk:"Linkup", sp:"Serper", pa:"Parallel", pp:"Perplexity", cl:"Claude native", deep:"Linkup deep answer"}
    n = len(ids)
    def rate(a, group):
        return count(a, group)/len(group)
    def money(a):
        return stats[a]["usd_per_query"]
    def score(a, group):
        return f'{count(a,group)}/{len(group)}'
    def bars(group, options):
        return ''.join(f'<div class="row"><span>{names[a]}</span><div class="track"><i class="{"focus" if a==lk else ""}" style="width:{rate(a,group):.4%}"></i></div><b>{score(a,group)}</b></div>' for a in options)
    # Wordmark from https://www.linkup.so/ (logo-wordmark.0lc6jkuh6qp51.svg)
    logo = (ROOT / "scripts/assets/linkup-wordmark.svg").read_text().replace("<svg ", '<svg role="img" aria-label="Linkup" ')
    def head(i, topic):
        return f'<section id="s{i}"><header>{logo}　 {topic}<span>22 DEC 2026　 0{i+1}</span></header>'
    def end(note):
        return f'<footer>{note}</footer></section>'
    def stack(a):
        cols = ["correct","incomplete","not_attempted","incorrect"]
        strip = ''.join(f'<i class="{k}" style="width:{stats[a][k]/n:.5%}"></i>' for k in cols)
        labels = ''.join(f'<span><em class="{k}"></em>{stats[a][k]} {lab}</span>' for k,lab in zip(cols,["correct","partial","declined","wrong"]))
        return f'<div class="pair"><b>{NAMES[a]}</b><strong>{stats[a]["accuracy"]:.0%} correct</strong></div><div class="strip">{strip}</div><div class="labels">{labels}</div>'
    def matrix(groups):
        return table(["Correct","Linkup","Serper","Parallel","Perplexity","Claude¹"],[
            [label]+[f'<span class="cell" style="--pct:{rate(a,g):.4%}">{score(a,g)}</span>' for a in [lk,sp,pa,pp,cl]]
            for label,g in groups])
    categories = matrix([(label,{i for i in ids if qs[i]["query_type"]==key}) for label,key in types])
    teams = matrix([(t,{i for i in ids if qs[i]["team"]==t.lower()}) for t in ["Tech","Legal","Tax","Risk","HR","Credit"]])
    def questions(group):
        labels = {"correct":"Correct","incomplete":"Partial","incorrect":"Wrong","not_attempted":"Declined"}
        return table(["Test question", "Linkup", "Serper", "Parallel", "Perplexity", "Claude native"], [
            [evidence(i,esc(qs[i]["query"]))] + [labels[recs[a,i]["grade"]] for a in [lk,sp,pa,pp,cl]]
            for i in sorted(group)])
    index = "".join(f'<details><summary>{label} ({len(g)})</summary>{questions(g)}</details>'
                    for label,g in [("Established facts",ids-fast),("Fast-changing facts",fast)])
    names.update({"sonar-pro":"Perplexity Agent", "linkup-answer-standard":"Linkup standard answer"})
    model = [[names[a],score(a,ids),stats[a]['incorrect'],f'{stats[a]["p50_latency_ms"]/1000:.1f} s',f'${money(a):.4f}'] for a in (deep,cl,"sonar-pro","linkup-answer-standard")]
    opts = [lk,pa,pp,sp,cl]
    scenario = [[names[a],rate(a,ids-fast),rate(a,fast),money(a)] for a in opts]
    projected = ''.join(f'<div class="row"><span>{names[a]}</span><div class="track"><i class="{"focus" if a==lk else ""}" style="width:{money(a)/money(cl):.4%}"></i></div><b data-usd="{money(a)}">${money(a)*20160:,.0f}</b></div>' for a in opts)
    preview = ''.join(f'<div class="row"><span>{names[a]}</span><div class="track"><i class="{"focus" if a==lk else ""}" style="width:{rate(a,ids):.4%}"></i></div><b>{rate(a,ids):.1%}</b></div>' for a in opts[:3])
    recovered = [i for i in ids if recs[lk,i]["grade"]=="correct" and recs[sp,i]["grade"]!="correct"]
    assert len(recovered)==gain
    origins = "".join(f'<div class="row"><span>{label}</span><div class="track"><i class="focus" style="width:{v/gain:.2%}"></i></div><b>{v} of {gain}</b></div>'
                      for grade,label in [("incomplete","Partial"),("not_attempted","Declined"),("incorrect","Wrong")]
                      for v in [sum(recs[sp,i]["grade"]==grade for i in recovered)])
    return STYLE + f"""
<nav><a href="#summary">Summary</a><a href="#s1">Results</a><a href="#s2">Research</a><a href="#s3">Costs</a><a href="#s4">Trial</a></nav><main>
<section id="summary"><header>{logo}　Client report<span>22 DEC 2026　 01</span></header>
<h1>Web search for the fund’s AI assistant</h1>
<p class="by">Prepared by Linkup for the Head of Engineering</p>
<h2>Executive summary</h2>
<p class="lead">We recommend a three-week trial of Linkup standard in the fund’s existing assistant, starting with the technology team.</p>
<p>We changed the search provider and kept the same answer model and prompt. The fund could try Linkup without changing its chat interface.</p>
<h3>Correct answers on the same {n} benchmark questions</h3>
{bars(ids,[lk,sp])}
<p>Linkup answered all {count(sp,ids)} questions Serper got right, plus {gain} more. The gain was 30 percentage points, with a 95% confidence interval of 19 to 40 points.</p>
<h2>Key findings</h2>
<div class="line"><b>Research quality</b> The largest gain came on questions that required several steps. Linkup answered 9 of 11 correctly and Serper answered one. On technology questions, the counts were 13 of 14 and 7 of 14.</div>
<div class="line"><b>Recent events</b> Of 25 questions about facts that change within days or weeks, Linkup answered 16 correctly and Parallel answered 23. All nine Linkup misses fell in this group.</div>
<div class="line"><b>Operating cost</b> At 10,000 questions, estimated API costs were ${cost*10000:.0f} for Linkup, ${money(sp)*10000:.0f} for Serper and ${rival*10000:.0f} for Parallel. Would fewer follow-up searches save ${extra:.0f} in staff time plus the cost of integration?</div>
<h2>Recommendation</h2>
<aside>Ask engineers to repeat a software comparison they did by hand. Record what they still need to look up. For desks that follow live events, we propose testing whether ranking recent primary sources higher improves the answers.</aside>
<p>The test could not reliably distinguish the accuracy of the three shortlisted providers. Choose the provider that gives employees the most usable answers within the fund’s error limit. If quality is close, use response time and total cost to decide.</p>
{end("Scope · One test on 22 December 2026. Linkup wrote the questions. Team and task results are exploratory. Parallel and Serper prices are provisional. The fund’s own model, traffic and employee preferences remain to be tested.")}
{head(1,"Evaluation results")}
<h1>What changed with Linkup?</h1>
{stack(lk)}{stack(sp)}
<p>The assistant kept all {count(sp,ids)} correct answers. On half of the {gain} questions it gained, the assistant had given a partial answer with Serper.</p>
<h3>How Serper answered those {gain} questions</h3>
{origins}
<h2>Which software could the engineers shortlist?</h2>
{bars(tech,[lk,sp])}
<p class="small">Correct answers on {len(tech)} technology questions. We examined team results after the test.</p>
{example("tech-14","The assistant named two projects with Serper. With Linkup, it listed five and identified the models each supported.")}
{table(["Search tool","What the assistant said about LibreChat"],[["Serper","Compatible with any AI provider"],["Linkup","Supports Anthropic, AWS Bedrock, OpenAI and Azure, among others"]])}
<h2>How did Linkup conduct the evaluation?</h2>
<p class="small">Linkup wrote the questions and used the same Claude Sonnet 5.5 prompt for each search API. We chose the comparisons with Serper, Parallel basic and Perplexity Search in advance. A correct answer had to include every required fact without contradicting the reference.</p>
<p class="small">We used 10 of 80 questions for development and excluded three without verified answers. Claude Opus graded answers without provider names. It agreed with one reviewer on 72% of 25 development answers (κ 0.53, target 0.70). Tomer reviewed most scored cases. Claude helped research references. We timed four calls at once.</p>
{end(evidence("tech-14","Browse the 67 questions, reference answers and provider responses"))}
{head(2,"Research tasks")}
<h1>Which tasks benefited most?</h1>
<h3>Correct answers by question type</h3>
{categories}
<p>Multi-step research accounted for eight of the 20 additional correct answers. One example involved both a court decision and a change in Delaware law.</p>
{example("legal-13","With Linkup, the assistant explained the original ruling, the appeal and Delaware’s legislation. With Serper, it left out the legislation. The Parallel and Perplexity answers omitted the original ruling.")}
<h2>How did results vary by team?</h2>
{teams}
<p>Linkup got all 12 legal questions right. The request about SEC rules required the assistant to distinguish court decisions from the agency’s own actions.</p>
{example("legal-14","The Linkup answer covered the court decisions and the proposal to rescind the climate rule. The Serper answer covered only the June 2025 withdrawals.")}
<h2>How well did the tools handle recent events?</h2>
{matrix([("Established",ids-fast),("Fast-changing",fast)])}
<p class="small">All four credit questions Linkup missed concerned facts that can change within days or weeks. We grouped facts that stay fixed or change over months or years as established. Each question set its own time window. Linkup standard used no date filter.</p>
<details><summary>Which dates counted in the test?</summary>{table(["Question","From","Through"],[["Exchange vulnerabilities","15 Dec","22 Dec"],["Chapter 11 filings","8 Dec","22 Dec"],["SEC court decisions","22 Nov","22 Dec"]])}
{example("credit-02","The request for the latest survey had no start date. Linkup and Claude found the October survey. Linkup reported that banks tightened standards. Claude also gave the net percentages for the two borrower groups, 1.7% and 5.1%.")}
</details>
<details class="index"><summary>Open all {n} questions, answers and grades</summary>{index}</details>
{end("¹ Claude native writes its own answers. Shading shows the share correct. Each table groups the same 67 questions. Small groups make these exploratory results sensitive to a few answers.")}
{head(3,"Provider selection")}
<h1>How did the providers perform?</h1>
{comparison}
<p class="small">The test could not reliably distinguish the accuracy of the three shortlisted providers. We found no clear difference in false claims in any of the three comparisons.</p>
<details><summary>How reliable are the results?</summary>
<p>Linkup led Serper by 30 percentage points. The 95% interval runs from 19 to 40 points. Positive values mean Linkup scored higher on that measure. For wrong answers, lower is better.</p>{registered}
<p>For unique correct answers, the first count belongs to Linkup and the second to the other provider. We used paired bootstrap intervals and exact McNemar tests with a Holm adjustment.</p></details>

<p class="small">“Current” is the share of answers the judge rated up to date. “Authority” averages the share of links to approved or reference sites across answers with citations. We did not verify citation support. Times include answer generation.</p>
<h2>How much does the mix of questions matter?</h2>
<label>Fast-changing questions <output id="share">{len(fast)/n:.1%}</output><input id="mix" type="range" min="0" max="100" step="any" value="{100*len(fast)/n}"></label>
<div id="rates" aria-live="polite">{preview}</div>
<p class="small">Parallel answered {count(pa,fast)} of the {len(fast)} fast-changing questions correctly. Linkup answered {count(lk,fast)}. The slider changes how often each type of question comes up. It assumes the same accuracy within each group.</p>
{example("tax-05","Linkup’s newest source was from July. The Parallel answer cited the OECD’s 30 October statement.")}
<h2>What would the fund pay each month?</h2>
<label>Questions per month <output id="volume">20,160</output><input type="range" min="0" max="100000" step="10" value="20160" id="vol"></label>
<div aria-live="polite">{projected}</div>
<p class="small">Monthly costs use the original mix of questions. The starting estimate assumes 120 employees each ask eight questions per day for 21 workdays. Serper and Parallel prices are provisional.</p>
<aside>Linkup cost {1-cost/rival:.0%} less per query than Parallel and {saving(stats):.0%} less per correct answer. We priced all three shortlisted search tools at $0.005 per call. The difference came from the tokens the answer model used.</aside>
<p class="small">Linkup standard with Sonnet cost {1-cost/money(cl):.0%} less per query than Claude native at API rates. Existing Claude subscriptions may cover that usage.</p>
<details><summary>Services that write the answer</summary>{table(["Service","Correct","Wrong","Median","API / query"],model)}<p>Linkup deep answer and Claude native each scored 60/67. This exploratory comparison found no clear difference in accuracy.</p></details>
<details><summary>Other settings and costs</summary>{other}<p>Perplexity Agent answered {score("sonar-pro",ids)} correctly, the highest count among services that write their own answers. The router chose search depth and filters for each question. At 10,000 questions Linkup costs ${extra:.0f} more than Serper, or ${extra/10000*n/gain:.3f} per additional correct answer at the test mix.</p></details>
{end("API estimates exclude integration, subscriptions and staff time. Use the trial to measure how much follow-up work each answer requires.")}
{head(4,"Trial plan")}
<h1>How should the fund run the trial?</h1>
<p>Ask each reviewer, “Could you use this answer without another search?” Give every provider the same unseen questions and compare the share of “yes” responses. Track material errors separately.</p>
<h2>Which settings should engineers use?</h2>
<div class="flow"><b>Fund’s assistant</b><span>Linkup · searchResults</span><b>Fund’s model</b></div>
<p>Start with standard search. Set <code>maxResults = 10</code> and leave domain filters off.</p>
{table(["Task","Setting","What to check"],[
["Multi-step research, rules and filings","standard","Open the primary source."],
["Simple lookup","fast if speed matters","In the exploratory results, fast scored 14/14 and standard scored 13/14."],
["News and current credit events","standard","Verify the event date. Parallel led on news."],
["Missing figure","deep sourcedAnswer","Use only if the team accepts an answer written by Linkup."]])}
<h2>How could Linkup tailor results for each desk?</h2>
<p>We propose a trial of custom ranking. Each desk could choose trusted sources and how much weight to give newer information. A date in the question would take priority.</p>
<p>For “new sanctions this week,” give recent official notices more weight. For “latest filing,” keep the newest applicable filing even if it is months old. Show the event date and source link beside each claim.</p>
<p class="small">We have not tested this ranking change. Compare it with standard search on unseen questions before enabling it.</p>
<h2>Who reviews the answers each week?</h2>
<div class="line"><b>Week 1 · Technology</b> Engineers connect Linkup and sample questions from each team’s search logs. Remove confidential details, agree on error limits and fix the settings before scoring.</div>
<div class="line"><b>Week 2 · Review</b> Legal, Tax, Risk and HR review answers from Serper and the three candidates in random order. Hide provider names. Reviewers check citations and record follow-up time.</div>
<div class="line"><b>Week 3 · Credit</b> Credit analysts verify recent events. Engineering rules out providers that exceed the error limit. Rank the rest by how often staff could use the answer without another search. Break ties on speed and cost.</div>
<aside>Choose Linkup if it meets the error limit and leads on usable answers. If quality is close, choose the lowest total cost at an acceptable speed. Keep Serper if the time saved cannot cover the switch.</aside>
<p>For this mix of questions, Linkup cost ${extra/10000*n/gain:.3f} more than Serper per additional correct answer. Include integration costs when you compare that premium with the value of staff time saved.</p>
{end("Decision requested · Authorize the technology team to run the trial. In week three, ask Engineering for a recommendation and costs based on actual use.")}
</main><script>const series={json.dumps(scenario)};</script>""" + SCRIPT

STYLE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Linkup | Web search for the fund’s AI assistant</title><style>
:root{--ink:#242424;--blue:#0063ba;--paper:#f8f8f8;--soft:#e6f1ec;--rule:#d1d1d1;--muted:#565656;--other:#757575;--bad:#eb653f;--bg:#ececec;--shade:#dedede;--brand:#7ca994}
@media screen and (prefers-color-scheme:dark){:root{--ink:#fff;--blue:#90c7ff;--paper:#1f2229;--soft:#24443e;--rule:#454951;--muted:#d1d1d1;--other:#96989e;--bad:#eb653f;--bg:#131518;--shade:#414751;--brand:#78a58f}header svg{filter:invert(1)}}
header svg{width:98px;height:auto;vertical-align:middle}
article{border-left:3px solid var(--brand);padding-left:1em;margin:.9em 0;font-size:.94em}
article p{margin:.25em 0}article b{font-weight:550}article b:before{content:"“"}article b:after{content:"”"}
.index details{margin-left:1em}.index td:first-child{width:38%}.index table{min-width:720px}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 system-ui;font-variant-numeric:tabular-nums}
nav{display:flex;justify-content:center;flex-wrap:wrap;position:sticky;top:0;background:var(--paper);z-index:2;border-bottom:1px solid var(--rule)}
a,summary{color:var(--blue);font-weight:600;cursor:pointer;font-size:.88em}a{padding:14px 2vw;text-decoration:none}a:hover,a.on{box-shadow:inset 0 -3px var(--blue)}
section{background:var(--paper);max-width:980px;margin:20px auto;padding:clamp(18px,5vw,62px);scroll-margin-top:56px}
header,footer,h3{font-size:.8em;color:var(--muted)}header{border-bottom:1px solid var(--rule);padding-bottom:1em}header b{font-size:1.55em;letter-spacing:-.05em;color:var(--blue)}header span{float:right;padding-top:.45em}
h1{font-size:clamp(24px,4vw,42px);font-weight:500;line-height:1.06;letter-spacing:-.032em;margin:.62em 0 .45em;text-wrap:balance}
strong,output{color:var(--blue);font-weight:inherit}h2{font-size:1.34em;font-weight:550;letter-spacing:-.03em;margin:1.15em 0 .45em;line-height:1.18}
h3{margin:1.6em 0 .85em;text-transform:uppercase;letter-spacing:.065em}p{margin:.65em 0}.small,footer{font-size:.83em;color:var(--muted)}footer{margin-top:1.35em;border-top:1px solid var(--rule);padding-top:.8em}
.pair,.labels,.strip,.flow{display:flex;align-items:center}.pair{justify-content:space-between;font-size:1.2em;margin-top:1em;font-weight:650}.strip{height:2.1em;gap:0;margin:.35em 0}
i{display:block;height:100%}.labels{flex-wrap:wrap;gap:4px 1.4em;font-size:.88em}.labels em{display:inline-block;width:.7em;height:.7em;margin-right:.4em}
.correct,.focus{background:var(--brand)}.incomplete{background:var(--other)}.not_attempted{background:var(--rule)}.incorrect{background:var(--bad)}
.line{display:grid;grid-template-columns:29% 1fr;gap:1em;border-top:1px solid var(--rule);padding:.7em 0;font-size:.93em}.labels+.line,.row+.line{margin-top:1.3em}.line b{color:var(--blue)}
aside{background:var(--soft);padding:1em;margin-top:1em;border-left:3px solid var(--bad);font-size:.93em}
.row,.whisk{display:grid;align-items:center;grid-template-columns:21% 1fr 5.2em;gap:.7em;margin:.55em 0;font-size:.94em}.row b,.whisk span{text-align:right}
.track{height:.95em;background:var(--bg)}.track i:not(.focus){background:var(--other)}.track i{transition:width .25s}
.whisk{grid-template-columns:21% 1fr 9em;margin:0}.axis{position:relative;height:2.4em}.axis:before{content:"";position:absolute;left:30.769%;height:100%;border-left:1px dashed var(--muted)}
.axis i,.axis em{position:absolute;background:var(--other);top:50%;height:3px;transform:translateY(-50%)}.axis em{width:.82em;height:.82em;border-radius:100%;background:var(--ink);transform:translate(-50%,-50%)}.whisk:first-of-type .axis i{background:var(--blue)}
.flow{justify-content:space-between;text-align:center;margin:1em 0;font-size:.9em}.flow>*{flex:1;padding:.8em .35em;background:var(--bg)}.flow span{flex:1.4;background:var(--soft);color:var(--blue)}.flow span:before{content:"→ ";float:left}.flow span:after{content:" →";float:right}
.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-size:.89em}td,th{text-align:right;border-bottom:1px solid var(--rule);padding:.56em .32em}th{color:var(--muted);font-weight:550}td:first-child,th:first-child{text-align:left}
.cell{display:block;padding:.21em .45em;background:linear-gradient(to right,var(--shade) var(--pct),transparent var(--pct))}td:nth-child(2) .cell{--shade:var(--soft);color:var(--blue);font-weight:750}
#s2 table{table-layout:fixed}#s2 th:first-child{width:21%}#s2 td{padding:.25em}#s4 td,#s4 th{text-align:left}#s3>div.scroll tbody tr:first-child{background:var(--soft);font-weight:650}
summary{padding:.3em 0}details{font-size:.93em}.quote{white-space:pre-wrap;overflow-wrap:anywhere}
label{display:flex;align-items:center;gap:1em;font-weight:600;font-size:.92em}input{flex:1;min-width:0;accent-color:var(--blue);height:32px}
@media(max-width:620px){body{font-size:14px}nav a{font-size:12px;padding:14px 1.4vw}header span{float:none;display:block}.row,.whisk{font-size:12px;gap:.45em}.row{grid-template-columns:6.7em 1fr 4em}.whisk{grid-template-columns:6em 1fr 8em}label{flex-wrap:wrap;gap:.4em}input{flex-basis:100%}.flow{flex-direction:column;align-items:stretch}.flow span:before{content:"↓"}.flow span:after{content:"↓"}.pair{font-size:1em}.labels{gap:.65em}.line{grid-template-columns:1fr;gap:.3em}.scroll{font-size:13px}#s2 table{min-width:485px}summary{padding:.9em 0}}
@media screen and (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
@media(prefers-reduced-motion:reduce){.track i{transition:none}}
@page{size:A4;margin:16mm}
@media print{body{--paper:white;background:white;font-size:10.2pt;print-color-adjust:exact;-webkit-print-color-adjust:exact}nav,details,input{display:none}section{margin:0;padding:0;break-before:page}section:first-child{break-before:auto}#s2,#s3{line-height:1.29;font-size:9.9pt}#s2 h2,#s3 h2{margin:.78em 0 .35em}#s4{line-height:1.28;font-size:9.9pt}#s4 h3{margin:1em 0 .45em}h1{font-size:2.05em}footer{font-size:.83em}.scroll{overflow:visible}.track i{transition:none}}

:root{--accent:#eb653f;--deep:#205b48;--bar:#397c65}
body{font-family:"Helvetica Neue",Arial,sans-serif}
section{position:relative;box-shadow:0 6px 24px #172a2110}
header{display:flex;align-items:center;gap:14px;font-weight:500;letter-spacing:.02em}
header span{margin-left:auto;font: .94em ui-monospace,Menlo,monospace}
header svg{flex-shrink:0;width:88px}
h1{font-weight:550;letter-spacing:-.04em}h2{font-weight:550;letter-spacing:-.025em}
h3{font:500 .84em/1.35 ui-monospace,Menlo,monospace;letter-spacing:.035em}
.pair strong,output,.line b,td:nth-child(2) .cell,summary,a{color:var(--deep)}
.correct,.focus{background:var(--bar)}.strip,.track{overflow:hidden;border-radius:3px}
.strip{height:1.75em}.track{height:.8em}.pair{margin-top:.8em}
aside{border-left:3px solid var(--brand);border-radius:0 6px 6px 0}
article{border-color:var(--accent);padding-left:1em}
article b{font-size:1.04em;font-weight:600}th{font-weight:600}
#s1 .scroll td:last-child,#s1 .scroll th:last-child{text-align:left}
#s1 .scroll td:first-child{width:24%}
#s1 .scroll tbody tr:last-child{background:var(--soft)}
footer{color:var(--muted)}nav a.on,nav a:hover{box-shadow:inset 0 -3px var(--accent)}
@media screen and (prefers-color-scheme:dark){:root{--deep:#a2dec2;--bar:#78a58f}}
@media(max-width:620px){header{flex-wrap:wrap;gap:7px}header span{margin-left:0}header svg{width:74px}}
@media print{section{box-shadow:none}body{font-size:10.45pt}header{padding-bottom:1.2em}h1{font-size:2.16em}#s1{line-height:1.33}#s2,#s3{font-size:10.3pt}#s4{font-size:9.85pt;line-height:1.26}#s4 h2{margin:.75em 0 .35em}#s4 .line{padding:.52em 0}footer{font-size:.86em}}
#summary{scroll-margin-top:56px}#summary header{border-top:4px solid var(--bar);padding-top:1.2em}
#summary h1{margin-bottom:.22em}#summary .by{color:var(--muted);margin:0 0 2em}
#summary .lead{font-size:1.17em;color:var(--deep);font-weight:550;line-height:1.33}
#summary .line{grid-template-columns:24% 1fr}#summary .track{height:1.2em}
@media(max-width:620px){#summary .line{grid-template-columns:1fr}nav a{padding:14px 1vw}}
@media print{#summary{font-size:10.4pt;line-height:1.32}#summary h2{margin:.9em 0 .4em}#summary .by{margin-bottom:1em}#s1{font-size:10pt;line-height:1.26}#s1 h2{margin:.9em 0 .4em}}
td.meter{background:linear-gradient(to right,var(--ink) var(--fill),transparent var(--fill)) no-repeat left bottom/100% 24%;font-variant-numeric:tabular-nums}
.out{font-weight:600;text-align:center;white-space:nowrap}.ok{background:#dff3ea;color:#15553e}.bad{background:#ffe0dc;color:#902f24}.part{background:#fff0cc;color:#76500e}.skip{background:#e5e9f2;color:#394562}
a.evidence{color:#155c48;text-decoration:underline;text-underline-offset:2px}
#s2 .index table{table-layout:auto}#s2 .index td:first-child{width:39%}
</style><script>addEventListener('DOMContentLoaded',()=>{if(location.protocol==='file:'){const links=[...document.querySelectorAll('a.evidence')];function offline(){links.forEach(a=>a.href='answers.html'+a.hash)}offline();onbeforeprint=()=>links.forEach(a=>a.href='https://tomereldor.github.io/linkup-fund-reports/answers.html'+a.hash);onafterprint=offline}})</script>"""

SCRIPT = """
<script>
const byId=id=>document.getElementById(id);
function update(){
 const pct=+byId('mix').value,volume=+byId('vol').value;
 byId('share').textContent=pct.toFixed(1)+'%';
 byId('volume').textContent=volume.toLocaleString('en-US');
 document.querySelectorAll('#rates .row').forEach((row,i)=>{
  const [,fixed,fast]=series[i], value=(100-pct)*fixed+pct*fast;
  row.querySelector('i').style.width=value+'%';
  row.querySelector('b').textContent=value.toFixed(1)+'%';
 });
 document.querySelectorAll('[data-usd]').forEach(label=>{
  label.textContent='$'+Math.round(volume*label.dataset.usd).toLocaleString('en-US');
  label.parentNode.querySelector('i').style.width=100*label.dataset.usd/series[4][3]*volume/Math.max(volume,20160)+'%';
 });
}
document.querySelectorAll('input').forEach(el=>el.addEventListener('input',update));
update();
const links=document.querySelectorAll('nav a');
const observer=new IntersectionObserver(entries=>entries.forEach(entry=>{
 if(!entry.isIntersecting)return;
 links.forEach(a=>a.classList.toggle('on',a.hash==='#'+entry.target.id));
 if(!matchMedia('(prefers-reduced-motion: reduce)').matches)
 entry.target.querySelectorAll('.strip,.track').forEach(el=>el.animate([{transform:'scaleX(0)',transformOrigin:'left'},{transform:'scaleX(1)',transformOrigin:'left'}],{duration:480,easing:'ease-out'}));
}),{rootMargin:'0px 0px -30% 0px'});
document.querySelectorAll('section').forEach(el=>observer.observe(el));
</script></html>"""
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", default=str(ROOT / "reports" / "client-report.html"))
    a = ap.parse_args()
    Path(a.out).write_text(build(a.run_dir), encoding="utf-8")
    print("wrote", a.out)
