"""Render the client handout using the report's offline styles."""
from html import escape
import re
from build_client_report import ROOT, STYLE
logo = (ROOT/'scripts/assets/linkup-wordmark.svg').read_text()
style = STYLE.replace('Linkup | Web search for the fund’s AI assistant','Fund assistant | User guide').replace('</style>', '''
td,th{text-align:left;vertical-align:top}td:first-child{width:16%;font-weight:600;color:var(--deep)}
@media print{section{font-size:10pt;line-height:1.32}h2{margin:.8em 0 .35em}h1{font-size:2.1em}}
</style>''')
out=style+f'<main><section><header>{logo}　Fund assistant · User guide<span>22 DEC 2026</span></header>'
table=False
for line in (ROOT.parent/'01-client/user-guide.md').read_text().splitlines():
    if line.startswith("Fund assistant pilot"):
        continue
    line=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',escape(line))
    if line.startswith('|'):
        if line.startswith('|---'):
            continue
        if not table:
            out+='<div class="scroll"><table>'
        tag='td' if table else 'th'
        table=True
        out+='<tr>'+''.join(f'<{tag}>{v}</{tag}>' for v in line.strip('|').split('|'))+'</tr>'
    else:
        if table:
            out+='</table></div>'
            table=False
        if not line:
            continue
        tag='h2' if line.startswith('##') else 'h1' if line.startswith('#') else 'p'
        out+=f'<{tag}>{line.lstrip("# ")}</{tag}>'
(ROOT/'reports/user-guide.html').write_text(out+'</section></main></html>')
