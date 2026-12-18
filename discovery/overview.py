"""Write overview.html: data/papers.json as one browsable page with venue, track, year and text filters."""
import collections, html, json
from common import ROOT

P = json.load(open(ROOT / "data/papers.json"))
e = lambda s: html.escape(str(s or ""), quote=True)
venues = collections.Counter(p["venue"] for p in P)
years = sorted({p["year"] for p in P})
tracks = sorted({p["track"] for p in P})
top = venues.most_common(1)[0][1]

# Candidate pool: the papers in the import files (ingest/), with their datasets; random sample: the first 100 of ingest/random_order.txt.
imp = {p["id"]: p for p in json.load(open(ROOT / "ingest/import/papers.json"))["papers"]}
sample = set((ROOT / "ingest/random_order.txt").read_text().split()[:100])
cand = {}
for c in json.load(open(ROOT / "ingest/candidates.json")):  # same rule as ingest/build.py: a paper listed twice keeps its main-track entry
    if c["paper_id"] in imp and (c["paper_id"] not in cand or cand[c["paper_id"]]["track"] != "main"):
        cand[c["paper_id"]] = c
pool = {c["id"]: pid for pid, c in cand.items()}  # data/papers.json id -> import id
assert len(pool) == len(imp) and sample <= set(imp), "ingest files out of step: rerun ingest/build.py and ingest/shuffle.py"
UNNAMED = "Unnamed new datasets"
ds_of = lambda p: sorted({UNNAMED if d.startswith("unnamed-") else d for d in imp[pool[p["id"]]]["datasets"]}) if p["id"] in pool else []
datasets = collections.Counter(d for p in P for d in ds_of(p))


def links(p):
    out = [f'<a href="{e(p["url"])}">page</a>'] if p["url"] else []
    if p["pdf_url"]:
        out.append(f'<a href="{e(p["pdf_url"])}">PDF</a>')
    if p.get("semantic_scholar"):
        out.append(f'<a href="{e(p["semantic_scholar"]["url"])}">Semantic Scholar</a>')
    return " · ".join(out)


def row(p):
    au = ", ".join(p["authors"][:6]) + (" et al." if len(p["authors"]) > 6 else "")
    track = "" if p["track"] == "main" else f' <span class="tk">{e(p["track"])}</span>'
    pid = pool.get(p["id"])
    tabs = "i" + ("c" if pid else "") + ("s" if pid in sample else "")
    return (f'<tr data-p="{tabs}" data-d="{e("|".join(ds_of(p)))}" data-v="{e(p["venue"])}" data-t="{e(p["track"])}" data-y="{p["year"]}" data-a="{int(p["in_acl_anthology"])}">'
            f'<td class="y">{p["year"]}</td>'
            f'<td><b>{e(p["title"])}</b><div class="au">{e(au)}</div><div class="ln">{links(p)}</div></td>'
            f'<td class="v" title="{e(p["venue_name"])}">{e(p["venue"])}{track}<div class="vn">{e(p["venue_name"])}'
            f'{"<br>ACL Anthology" if p["in_acl_anthology"] else ""}</div></td></tr>')


bars = lambda c: "".join(f'<li><button data-v="{e(v)}" aria-pressed="false"><span class="n">{e(v)}</span>'
                         f'<span class="t"><i style="width:{100 * n / c.most_common(1)[0][1]:.1f}%"></i></span><span class="c">{n}</span></button></li>'
                         for v, n in c.most_common())
n_acl = sum(p["in_acl_anthology"] for p in P)
opt = lambda xs: "".join(f'<option value="{e(x)}">{e(x)}</option>' for x in xs)
n_s2 = sum(bool(p.get("semantic_scholar")) for p in P)
n_pdf = sum(bool(p["pdf_url"]) for p in P)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sign language processing papers at major venues</title>
<style>
:root{{color-scheme:light dark;--bg:#fff;--ink:#191919;--mut:#666;--line:#e4e4e4;--soft:#f5f5f4;--bar:#2a78d6}}
@media(prefers-color-scheme:dark){{:root{{--bg:#191919;--ink:#efefef;--mut:#a3a3a3;--line:#343434;--soft:#222;--bar:#3987e5}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}}
main{{max-width:1240px;margin:auto;padding:40px 24px 80px}}h1{{font-size:30px;line-height:1.2;margin:0 0 12px;text-wrap:balance}}h2{{font-size:19px;margin:36px 0 4px}}
p{{max-width:75ch;margin:0 0 10px}}.mut{{color:var(--mut)}}a{{color:inherit;text-decoration-color:var(--bar);text-underline-offset:3px}}
button{{font:inherit;color:inherit;background:none;border:0;cursor:pointer;text-align:left}}
:focus-visible{{outline:2px solid var(--bar);outline-offset:2px}}
.bars{{list-style:none;margin:12px 0;padding:0;columns:2;column-gap:40px}}.bars li{{break-inside:avoid}}
.bars button{{display:grid;grid-template-columns:minmax(0,10em) 1fr 3em;gap:10px;align-items:center;width:100%;padding:3px 6px;border-radius:4px}}
.bars button:hover,.bars button.on{{background:var(--soft)}}.n{{font-size:14px}}.t i{{display:block;height:10px;background:var(--bar);border-radius:0 4px 4px 0}}.c{{text-align:right;font-variant-numeric:tabular-nums}}
.btn,select,input{{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:7px 10px}}
.bar{{margin-top:24px;position:sticky;top:0;background:var(--bg);display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line);z-index:1}}#q{{flex:1 1 260px;min-width:0}}#v{{max-width:20em}}#num{{margin-left:auto}}
table{{border-collapse:collapse;width:100%;table-layout:fixed}}th{{text-align:left;font-size:13px;color:var(--mut);font-weight:500;padding:10px 12px 6px 0}}
td{{vertical-align:top;padding:12px 12px 12px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}}.y{{font-variant-numeric:tabular-nums}}
.au,.ln{{color:var(--mut);font-size:13px;margin-top:2px}}.v{{font-size:14px}}.vn{{color:var(--mut);font-size:12px;margin-top:2px}}
.tk{{font-size:11px;border:1px solid var(--mut);border-radius:3px;padding:0 4px;margin-left:4px;color:var(--mut)}}
[role=tablist]{{display:flex;gap:4px;margin-top:24px;border-bottom:1px solid var(--line)}}
[role=tab]{{padding:8px 14px;border-bottom:2px solid transparent;margin-bottom:-1px;color:var(--mut)}}[role=tab][aria-selected=true]{{border-color:var(--bar);color:var(--ink);font-weight:600}}
#tabnote{{margin-top:10px}}
@media(max-width:760px){{.bars{{columns:1}}.bar{{position:static}}table,tbody{{display:block}}thead{{display:none}}tr{{display:block;border-top:1px solid var(--line);padding:12px 0}}tr[hidden]{{display:none}}td{{display:block;border:0;padding:0 0 4px}}.y{{display:inline-block;margin-right:8px}}}}
</style></head><body><main>
<h1>Sign language processing papers at major venues</h1>
<p>{len(P)} papers from {len(venues)} venues, {years[0]} to {years[-1]}. {n_pdf} have a PDF link and {n_s2} a Semantic Scholar link.</p>
<details><summary>How this was made, and its limits</summary>
<p style="margin-top:10px">Papers were harvested from each venue's proceedings, DBLP and Semantic Scholar, matched against broad sign language search terms, merged, and screened by hand.
Accessibility and HCI venues (ASSETS, CHI, HCI International, ICCHP, …) are not covered. FG, ACM MM, TPAMI, IJCV and JMLR were searched mostly by title.
Papers from the ACL Anthology are listed under their own conference, journal or workshop (ACL, LREC, WSLP, …) and marked "ACL Anthology".
Other workshops are listed under their host conference, except the sign language workshop series SLRTP, SLTAT and Sign-Lang@LREC.
Method, known gaps and the data: <a href="https://github.com/repro-sign/major-venues-discovery">github.com/repro-sign/major-venues-discovery</a>.</p></details>
<div role="tablist" aria-label="Paper pool">
<button role="tab" aria-selected="true" data-p="i" data-note="All {len(P)} papers discovered.">Initial pool</button>
<button role="tab" aria-selected="false" data-p="c" data-note="The {len(imp)} papers kept for the review platform: published 2017–2026, with a public PDF and a Semantic Scholar id, not yet on the platform, and meeting the basic criteria.">Candidate pool</button>
<button role="tab" aria-selected="false" data-p="s" data-note="The first {len(sample)} papers of a fixed random order of the candidate pool (ingest/random_order.txt).">Random sample</button></div>
<p id="tabnote" class="mut"></p>
<div class="bar"><input id="q" type="search" placeholder="Search titles, authors, venues" aria-label="Search">
<select id="v" aria-label="Venue"><option value="">All venues</option>{opt(v for v, _ in venues.most_common())}</select>
<select id="t" aria-label="Track"><option value="">All tracks</option>{opt(tracks)}</select>
<label>From <select id="y1"><option value="">{years[0]}</option>{opt(years)}</select></label>
<label>to <select id="y2"><option value="">{years[-1]}</option>{opt(reversed(years))}</select></label>
<label><input type="checkbox" id="a"> Only ACL Anthology ({n_acl})</label>
<span id="num" class="mut" aria-live="polite"></span></div>
<h2>Papers per venue</h2>
<p class="mut">Counts follow the filters above. Select a venue to filter the papers below; select it again to clear.</p>
<ol id="bars" class="bars">{bars(venues)}</ol>
<button class="btn" id="more" aria-expanded="false"></button>
<h2>Papers per dataset</h2>
<p class="mut">Datasets used in each paper's main experiment, as pre-filled for the review platform; known only for papers in the candidate pool.
New datasets without a name are counted together. Counts follow the filters above. Select a dataset to filter the papers below; select it again to clear.</p>
<ol id="dbars" class="bars">{bars(datasets)}</ol>
<button class="btn" id="dmore" aria-expanded="false"></button>
<h2 id="papers">Papers</h2>
<table><colgroup><col style="width:4.5em"><col><col style="width:16em"></colgroup>
<thead><tr><th>Year</th><th>Paper</th><th>Venue</th></tr></thead><tbody>
{"".join(row(p) for p in P)}
</tbody></table></main>
<script>
const $=s=>document.querySelector(s),T=[...document.querySelectorAll('[role=tab]')],
list=id=>[...document.querySelectorAll('#'+id+' li')].map((e,i)=>({{e,i,b:e.querySelector('button'),v:e.querySelector('button').dataset.v,n:e.querySelector('.c'),w:e.querySelector('i')}})),
BV=list('bars'),BD=list('dbars'),
R=[...document.querySelectorAll('tbody tr')].map(e=>({{e,s:e.textContent.toLowerCase(),p:e.dataset.p,d:e.dataset.d?e.dataset.d.split('|'):[],v:e.dataset.v,t:e.dataset.t,a:e.dataset.a==='1',y:+e.dataset.y}}));
let ds='';
// Bars sorted by their count under the current filters; empty ones drop out, the selected one stays.
function draw(B,c,sel,id,more,what){{const top=Math.max(1,...Object.values(c)),L=B.filter(l=>c[l.v]||l.v===sel).sort((x,y)=>(c[y.v]||0)-(c[x.v]||0)||x.i-y.i),ol=$('#'+id),all=ol.classList.contains('all');
for(const l of B)l.e.hidden=true;
L.forEach((l,k)=>{{const m=c[l.v]||0,on=l.v===sel;l.e.hidden=!all&&k>=24&&!on;l.n.textContent=m;l.w.style.width=(100*m/top)+'%';
l.b.classList.toggle('on',on);l.b.setAttribute('aria-pressed',on);ol.append(l.e)}});
const b=$('#'+more);b.hidden=L.length<=24;b.textContent=all?'Show top 24 only':'Show all '+L.length+' '+what;b.setAttribute('aria-expanded',all)}}
function go(){{const tab=T.find(b=>b.getAttribute('aria-selected')==='true').dataset.p,w=$('#q').value.toLowerCase().split(/\\s+/).filter(Boolean),v=$('#v').value,t=$('#t').value,a=$('#a').checked,[lo,hi]=[+$('#y1').value||0,+$('#y2').value||9999].sort((a,b)=>a-b);let n=0,N=0;
const cv={{}},cd={{}};
for(const r of R){{const inTab=r.p.includes(tab),rest=inTab&&(!t||r.t===t)&&(!a||r.a)&&r.y>=lo&&r.y<=hi&&w.every(x=>r.s.includes(x)),vok=!v||r.v===v,dok=!ds||r.d.includes(ds),ok=rest&&vok&&dok;
if(rest&&dok)cv[r.v]=(cv[r.v]||0)+1;if(rest&&vok)for(const d of r.d)cd[d]=(cd[d]||0)+1;r.e.hidden=!ok;n+=ok;N+=inTab}}
$('#num').textContent=n===N?n+' papers':n+' of '+N+' papers';
draw(BV,cv,v,'bars','more','venues');draw(BD,cd,ds,'dbars','dmore','datasets')}}
for(const i of ['#q','#v','#t','#a','#y1','#y2'])$(i).addEventListener('input',go);
T.forEach(b=>b.onclick=()=>{{T.forEach(x=>x.setAttribute('aria-selected',x===b));$('#y1').value=b.dataset.p==='i'?'':'2017';$('#tabnote').textContent=b.dataset.note;go()}});
$('#tabnote').textContent=T[0].dataset.note;
$('#bars').addEventListener('click',e=>{{const b=e.target.closest('button[data-v]');if(!b)return;$('#v').value=$('#v').value===b.dataset.v?'':b.dataset.v;go();$('#papers').scrollIntoView()}});
$('#dbars').addEventListener('click',e=>{{const b=e.target.closest('button[data-v]');if(!b)return;ds=ds===b.dataset.v?'':b.dataset.v;go();$('#papers').scrollIntoView()}});
$('#more').onclick=()=>{{$('#bars').classList.toggle('all');go()}};
$('#dmore').onclick=()=>{{$('#dbars').classList.toggle('all');go()}};
go();
</script></body></html>
"""
(ROOT / "overview.html").write_text(page)
print(f"overview.html: {len(P)} papers")
