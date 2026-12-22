"""Publish only the scored questions and answer evidence from the saved evaluation."""
from build_client_report import ROOT, esc, load, NAMES
from urllib.parse import urlsplit
qs,ids,records=load(ROOT/'runs/2026-12-22')
assert len(ids)==67 and len(records)==938
labels=dict(correct='Correct',incorrect='Wrong',incomplete='Partial',not_attempted='Declined')
order=['linkup-standard','parallel-basic','perplexity-search','serper','claude-websearch']
order += [a for a in NAMES if a not in order]
def links(urls):
    out=[]
    for url in dict.fromkeys(urls or []):
        u=urlsplit(url)
        if u.scheme in ('https','http') and u.hostname and not u.username and not u.query:
            out.append(f'<a href="{esc(url)}" target="_blank" rel="noreferrer">{esc(u.hostname)}</a>')
    return ' · '.join(out)
def response(a,i):
    r=records[a,i]
    g=r['grade']
    cites=links(r['cited_urls'])
    return f"""<details><summary><span class="{g}">{labels[g]}</span> {esc(NAMES[a])}</summary>
    <div><small>{r['total_latency_ms']/1000:.2f} s · ${r['total_cost_usd']:.4f} · {r['n_cited']} citations</small>
    <p>{esc(r['answer'] or 'No answer text returned.')}</p>{cites}
    <aside><b>Judge’s assessment</b><p>{esc(r['rationale'])}</p></aside></div></details>"""
def case(i):
    q=qs[i]
    sources=links([e['url'] for e in q.get('gold_evidence') or [] if isinstance(e,dict) and e.get('url')])
    return f"""<article id="{i}"><small>{i} · {esc(q['team'])} · {esc(q['query_type'].replace('_',' '))}</small>
    <h1>{esc(q['query'])}</h1><aside><b>Reference answer</b><p>{esc(q['gold_answer'])}</p>{sources}</aside>
    <h2>Provider answers</h2>Open a row to see the original response, available source links and the judge’s assessment.
    {''.join(response(a,i) for a in order)}</article>"""
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Answer evidence | Fund search evaluation</title>
<style>body{margin:2em auto;max-width:820px;padding:0 5%;font:16px/1.5 system-ui;color:#222;overflow-wrap:anywhere}header{border-top:4px solid #337759;padding:1em 0;display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px}a{color:#145640}select{font:inherit;padding:.45em;max-width:100%}article{display:none;margin:1em 0}article:target{display:block;scroll-margin-top:9em}h1{font-size:clamp(22px,4vw,31px);line-height:1.2}aside{background:#eef6f1;padding:1em;margin:1em 0}summary{cursor:pointer;padding:12px 0;font-weight:600}summary:hover{background:#f5f5f5}details{border-bottom:1px solid #ddd}details div{padding:1em}span{display:inline-block;text-align:center;width:6em;padding:.2em;margin-right:.6em;font-size:14px}p{white-space:pre-wrap}small{color:#50575a}.correct{background:#dff3ea;color:#15553e}.incorrect{background:#ffe0dc;color:#902f24}.incomplete{background:#fff0cc;color:#76500e}.not_attempted{background:#e5e9f2;color:#394562}</style>
<header><b>Fund search evaluation · 22 December 2026</b><label>Question <select onchange="location.hash=this.value">"""
page+=''.join(f'<option>{i}</option>' for i in sorted(ids))+'</select></label></header>'
page+=''.join(case(i) for i in sorted(ids))
page+="""<script>function show(){let id=location.hash.slice(1);if(!document.getElementById(id)){location.replace('#risk-06');return}document.querySelector('select').value=id;window.scrollTo(0,0)}onhashchange=show;show()</script></html>"""
(ROOT/'reports/answers.html').write_text(page)
