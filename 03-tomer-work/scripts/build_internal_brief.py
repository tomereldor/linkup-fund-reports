"""Offline engineering brief for the 22 December run. Reads cached data only."""
import json
from pathlib import Path
from build_client_report import ROOT, STYLE, load, table, summarize, esc, evidence

run = ROOT / "runs/2026-12-22"
qs, ids, records = load(run)
ids = sorted(ids)
assert len(ids)==67
lk, pa, pp, rt = 'linkup-standard','parallel-basic','perplexity-search','linkup-routed'
fast = [i for i in ids if qs[i]['freshness']=='fast']
stable = sorted(set(ids)-set(fast))
miss = [i for i in ids if records[lk,i]['grade']!='correct']
assert len(miss)==9 and set(miss)<=set(fast)
def stats(a, group=ids):
    return summarize([records[a,i] for i in group])
def bar(label, value, total, unit='', focus=False):
    return f'<div class="row"><span>{label}</span><div class="track"><i class="{"focus" if focus else ""}" style="width:{value/total:.3%}"></i></div><b>{value}{unit}</b></div>'
logo=(ROOT/'scripts/assets/linkup-wordmark.svg').read_text()
def start(page,topic):
    return f'<section><header>{logo} Internal · {topic}<span>22 DEC 2026　 0{page}</span></header>'
def end(note):
    return f'<footer>Linkup engineering　 /　 {note}</footer></section>'
def measures(a,name):
    s=stats(a)
    return [name,s["correct"],s["incorrect"],s["not_attempted"],f'{s["p50_latency_ms"]/1000:.1f}s',f'{s["p95_latency_ms"]/1000:.1f}s',f'${s["usd_per_query"]:.4f}']
names={lk:"Standard",pa:"Parallel",pp:"Perplexity","linkup-fast":"Fast","linkup-deep":"Deep",rt:"Router","linkup-answer-standard":"Answer standard","linkup-answer-deep":"Answer deep"}
trace=[]
for a in ['linkup-fast',lk,'linkup-deep',pa]:
    hits=['CVE-2026-139928' in json.dumps(r) for r in json.loads((run/a/'tech-04.json').read_text())['response']['results']]
    assert len(hits)==10
    trace.append([names[a]]+['<b class="hit">●</b>' if hit else '·' for hit in hits]+[dict(correct='Correct',incorrect='Wrong',not_attempted='Declined',incomplete='Partial')[records[a,'tech-04']['grade']]])
domains=[i for i in ids if records[rt,i]['router_intent']['domains']]
def authority(a):
    return bar(names[a],round(stats(a)['source_quality']*100),100,'%',a==lk)
def split(a):
    s=summarize([records[a if i in fast else lk,i] for i in ids])
    return [names.get(a,'Perplexity Agent'),s['correct'],s['incorrect'],f'${10000*s["usd_per_query"]:,.0f}']
issues={'credit-02':'Fed survey percentages','credit-05':'December litigation update','credit-08':'Shutdown and notes balance','credit-15':'June emergence from bankruptcy','risk-04':'No conclusion on OFAC actions','risk-06':'FINRA date differs by one day','tax-05':'OECD updates after July','tax-14':'Luxembourg enactment','tech-04':'Exchange Online advisory'}
assert set(issues)==set(miss)
def grade(a,i):
    return dict(correct='Correct',incomplete='Partial',incorrect='Wrong',not_attempted='Declined')[records[a,i]['grade']]
news=[i for i in fast if qs[i]['query_type']=='fresh_news']
def recent_row(a):
    s=stats(a,fast)
    return [names.get(a,'Perplexity Agent'), f'{stats(a,news)["correct"]}/{len(news)}', f'{s["correct"]}/{len(fast)}',s["incorrect"],f'${s["usd_per_query"]:.4f}']
page=STYLE.replace('Linkup | Web search for the fund’s AI assistant','Linkup | Fund evaluation · Internal').replace('</style>','''
header{border-top:3px solid var(--accent);padding-top:1em}
.row{grid-template-columns:30% 1fr 5em}
.hit{color:var(--deep);font-size:1.2em}td:has(.hit){background:var(--soft)}
td,th{padding:.49em .4em}article{padding:.1em 1em}h2{margin-top:1em}
section:nth-child(3) td,section:last-child td,section:nth-child(3) th,section:last-child th{text-align:left;vertical-align:top}section:last-child td:first-child{width:24%}@media print{section:nth-child(3),section:nth-child(4){font-size:9.8pt;line-height:1.28}section:nth-child(3) .line{padding:.4em 0}section{font-size:10.2pt;line-height:1.31}section:last-child{font-size:9.85pt}section:last-child .line{padding:.52em 0}h1{font-size:2.05em}}
section:first-child td:nth-child(2),section:first-child th:nth-child(2){text-align:left}
section:first-child td:first-child{white-space:nowrap}
@media print{section:first-child{font-size:9.6pt;line-height:1.24}section:first-child td{padding:.37em}section:first-child h3{margin:.75em 0 .25em}section:first-child h1{margin-top:.25em}}
</style>''')+f"""<main>
{start(1,'Executive summary')}
<h3>Proposed main product change</h3>
<h1>A provider-agnostic search gateway</h1>
<aside><b>How to win this fund and similar deals</b><br>Offer one integration. Keep Linkup as the default and let the fund approve another provider for recent news. Other customers could set their own exceptions without building a second integration. Test the proposal on page 4 before promising it.</aside>
<p>Start with Linkup standard. All nine misses involved changing facts. On news, Parallel got 12 of 12 right and Linkup got seven.</p>
<h3>Correct answers · exploratory split</h3>
{bar("Linkup · established",stats(lk,stable)["correct"],len(stable),"/42",True)}
{bar("Parallel · established",stats(pa,stable)["correct"],len(stable),"/42")}
{bar("Linkup · fast-changing",stats(lk,fast)["correct"],len(fast),"/25",True)}
{bar("Parallel · fast-changing",stats(pa,fast)["correct"],len(fast),"/25")}
<aside>Linkup got 20 additional answers right and kept all 38 Serper got right. On two other questions, Serper declined and Linkup made a false claim. Add both to the regression suite.</aside>
<h2>Cases to replay first</h2>
{table(["Open Q&A","Missing or disputed detail","Linkup","Parallel","Perplexity"],[[evidence(i,i),issues[i],grade(lk,i),grade(pa,i),grade(pp,i)] for i in sorted(miss,key=lambda i:grade(lk,i)!='Wrong')])}
<p>Check the FINRA date against the notice. For the four credit misses, check which facts reached the answer model.</p>

<p>Standard search answered 58/67 correctly. The 30-point gain over Serper was clear. The gaps to Parallel and Perplexity were inconclusive.</p>
{end("FB-01, FB-07 · 67 test questions · one run · same Sonnet prompt for each search API. The group comparisons are exploratory.")}
{start(2,'Retrieval diagnostics')}
<h1>Which searches found the Exchange advisory ID?</h1>
<article><b>{esc(qs["tech-04"]["query"])}</b><p>The reference window ran from 15 to 22 December 2026. The test reference identifies CVE-2026-139928, published on 17 December.</p></article>
<h3>Positions containing the exact ID · {evidence("tech-04","Open answers")}</h3>
{table(["Search",*range(1,11),"Grade"],trace)}
<p class="small">● Exact identifier present in the raw result object. A small gray dot means no exact match. Check whether the excerpt sent to the model still contained the ID and the date.</p>
<p>Deep search returned the ID at ranks 3 and 8. Standard returned ten results without it. Inspect the pages, event dates and the 4,000-character excerpts the model received. Check for alternate descriptions before attributing the failure to indexing.</p>
<h2>Test source ranking separately</h2>
<h3>Mean share of citations on approved or reference domains</h3>
{''.join(authority(a) for a in [lk,rt,pa,pp])}
<p>On the {len(domains)} questions where the router applied a domain filter, standard got {stats(lk,domains)['correct']} right and the router got {stats(rt,domains)['correct']}. The router also changed depth and dates. The chart covers all citing answers, not just those {len(domains)} questions.</p>
<aside>Search engineering · Replay the same queries with fixed depth and dates. Compare unrestricted results, a domain filter and a preference for official sources. Have reviewers verify each cited claim. Retain the preference only if support improves without losing complete answers.</aside>
<h2>Make the time window explicit</h2>
<p>Indexing team · For each missed event, record publication, first crawl, first searchable timestamp and first appearance in the top ten. If the page was searchable in time, investigate ranking. If the excerpt contained the fact, inspect the answer prompt.</p>
{end("FB-03, FB-04, FB-07 · Direct inspection limited to the four saved tech-04 responses. No API calls or grade changes.")}
{start(3,'Experiment plan')}
<h1>When is a second search worth it?</h1>
{table(["Linkup setting","Right","Wrong","Declined","p50","p95","$ / query"],[measures(a,names[a]) for a in ['linkup-fast',lk,'linkup-deep',rt,'linkup-answer-standard','linkup-answer-deep']])}
<p class="small">67 questions per setting. We ran four requests at a time and included answer generation in the timings. The last two settings use Linkup’s own writer. Standard and deep search each answered 16 of 25 fast-changing questions correctly.</p>
<h2>Proposed tests in priority order</h2>
<div class="line"><b>01 · Search</b> Test a deep retry when a recent-event answer lacks dated evidence. Compare with standard on unseen requests. Count recovered answers and new errors. Include both calls in cost and p95.</div>
<div class="line"><b>02 · Answers</b> Review the six questions Linkup’s standard answer service declined. Compare credit-04 and risk-04 to separate missing facts from uncertainty about a negative finding. Let the assistant decline when evidence is weak.</div>
<div class="line"><b>03 · FDE</b> Ask each desk which sources it relies on. Try showing the date and source beside each claim. Compare with the current assistant. Measure time to verify the answer.</div>
<h2>How to tune recency for the fund</h2>
<p>Let each desk set a preference for recency and trusted sources. Detect time cues in the question. An explicit date range takes precedence. If the intent is unclear, keep standard search and ask for dates when they affect the answer.</p>
{table(["Intent","Proposed ranking rule","Failure to watch"],[
["New sanctions this week","Favor official notices in the requested week.","A new article describes an old event."],
["Latest 10-Q","Prefer the most recent applicable filing.","A short cutoff hides the filing."],
["Original ruling","Prioritize the dated court opinion.","Commentary displaces the ruling."]])}
<p>Evaluation team · Test news, filings and live credit separately. Group events by age at query time (0 to 1, 2 to 7, 8 to 30 and over 30 days). Record time zones and distinguish event dates from publication dates. These are proposed test bands. The original run used no universal cutoff.</p>
<aside>Keep depth and source preferences fixed. Compare recency weighting off, low and high on the same queries. Select the smallest change that improves dated evidence without increasing false claims. Confirm on unseen cases before rollout.</aside>
{end("FB-02, FB-05, FB-07 · Test the ranking change independently from the retry. Reranking cannot recover absent documents.")}
{start(4,'Proposed main product change')}
<h1>A provider-agnostic search gateway</h1>
<p>Give the fund one integration and one place to set search policy. Linkup would handle requests by default. For a narrow class of questions where another provider consistently does better, the gateway could route the request to that provider.</p>
<div class="flow"><b>Fund’s assistant</b><span>Linkup gateway</span><b>Approved provider</b></div>
<h2>Which provider should we test first?</h2>
{table(["Provider","News","Changing facts","Wrong¹","Cost / ask¹"],[recent_row(a) for a in [lk,pp,pa,'sonar-pro']])}
<p class="small">¹ Wrong answers and mean cost cover the 25 changing questions. The 12 news questions are a subset. Search costs include Sonnet. Perplexity Agent writes its own answer.</p>
<p>Test Perplexity Agent first where the fund accepts a finished answer. Both got 23 of 25 right. Agent cost less but gave two wrong answers. Parallel gave none. If the fund requires its own model, test Parallel first. Perplexity Search keeps the model but costs more than Linkup standard on this slice.</p>
<h2>How much could routing save?</h2>
{table(["Provider for 25 changing questions","Right / 67","Wrong","$ / 10k"],[split(a) for a in [lk,pa,pp,'sonar-pro']])}
<p>We used the test labels to simulate perfect routing. Linkup standard handled the other 42 questions. These estimates exclude routing errors, integration costs and gateway fees. Parallel alone scored 62/67 at about $298 per 10,000. Its price is provisional.</p>
<aside>The fund could maintain one integration and negotiate one contract. Ask whether the fund accepts approved upstream providers. If it requires one underlying provider, offer Linkup-only tuning instead.</aside>
{end("FB-06 · Proposed product, not an available feature or a price quote. No query went through a gateway in this evaluation.")}
{start(5,'Engineering decision')}
<h1>What would justify building the gateway?</h1>
<p>Approve an offline prototype first. Compare it with tuned Linkup and the best eligible single provider. Start a live trial only if staff get more usable answers and the added cost and delay fit the fund’s limits.</p>
<h2>Routing policy for the prototype</h2>
<div class="line"><b>1 · Check permissions</b> Apply the customer’s approved provider list, allowed data classes and answer format before scoring routes. Keep restricted requests on an authorized path. Block them if none exists.</div>
<div class="line"><b>2 · Detect intent</b> Estimate the task, date window and confidence from the query. Use Linkup unless the query matches a verified exception. Keep uncertain cases on Linkup.</div>
<div class="line"><b>3 · Choose one route</b> Send approved requests to one provider. Return the source, event date and provider. Keep search results separate from finished answers. If a call fails, follow the approved fallback or report the failure.</div>
<h2>Who needs to sign off?</h2>
{table(["Owner","Deliverable","Reason to stop"],[
["FDE and evaluation","Hide provider names. Score new requests by desk and route.","A gain disappears outside the original set."],
["Engineering","Measure end-to-end p95, failure rate and cost including retries.","Latency exceeds the fund’s limit."],
["Product and finance","Compare margin after upstream fees with a capped Linkup deep retry.","Neither option covers its costs."],
["Legal and security","Confirm resale rights, customer consent, retention and audit controls.","Any provider lacks approval."]])}
<aside>For the Parallel split, the estimated saving over Parallel alone is only about $36 per 10,000 questions before overhead. The team needs a quality gain to justify the extra complexity.</aside>
<h2>Evidence to collect before the next meeting</h2>
<p>Ask the fund for its task mix and error tolerance. Ask Search Engineering for indexing traces. Have a second reviewer check citations and disputed dates. Repeat the test on several dates before defining a permanent routing rule.</p>
{end("One judge. Blind agreement on development answers was 72% (κ 0.53). Tomer reviewed most scored cases. See docs/METHOD.md and FEEDBACK.md.")}
</main></html>"""
(ROOT/'reports/linkup-internal.html').write_text(page)
