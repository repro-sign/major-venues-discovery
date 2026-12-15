"""ICLR, TMLR and COLM accepted papers from official non-OpenReview sources (the OpenReview API is behind a bot challenge).
ICLR: proceedings.iclr.cc (2024+), the iclr.cc virtual-site JSON of accepted orals/posters with abstracts (2020+),
the iclr.cc schedule (2018-2019) and the iclr.cc archive pages (2013-2016). TMLR: jmlr.org/tmlr/papers.
COLM: colmweb.org accepted-papers pages and the colm.cc virtual-site JSON. Title AND abstract match where the
listing has abstracts, otherwise title match; candidates' own pages are fetched for abstracts when they exist."""
import ast, json, re, urllib.error
from urllib.parse import urljoin
from common import clean, get, matches, record, save, title_key

records, coverage = [], []
row = lambda venue, year, track, listed, matched, url, note: coverage.append(
    dict(venue=venue, year=year, track=track, listed=listed, matched=matched, url=url, note=note))
orid = lambda u: (re.search(r"[?&]id=([\w-]+)", u or "") or [None, ""])[1]


def proc_page(url):
    """Abstract, authors, pdf, doi from a proceedings.iclr.cc paper page."""
    h = get(url)
    meta = lambda k: re.findall(rf'<meta name="citation_{k}" content="([^"]*)"', h)
    ab = re.search(r'<p class="paper-abstract">(.*?)</section>', h, re.S)
    return dict(abstract=ab[1] if ab else "", authors=[" ".join(reversed(a.split(", ", 1))) for a in meta("author")],
                pdf_url=(meta("pdf_url") or [""])[0], doi=(meta("doi") or [""])[0])


def virtual_json(site, venue, year):
    """{title key: entry} of accepted orals/posters in the official virtual-site JSON, or {} when there is none."""
    try:
        res = json.loads(get(f"https://{site}/static/virtual/data/{venue.lower()}-{year}-orals-posters.json"))["results"]
    except urllib.error.HTTPError as e:  # 404 for years without a virtual site; any other failure stops the run
        if e.code != 404:
            raise
        print(f"{venue} {year}: no virtual-site JSON ({e})")
        return {}
    out = {}
    for x in res:  # orals appear twice (oral and poster event); decision is set by the conference
        if x.get("decision") in (None, "") or str(x["decision"]).lower().startswith(("accept", "poster", "oral", "spotlight")):
            out.setdefault(title_key(x["name"]), x)
    return out


def authors_of(x):
    a = x.get("authors") or []
    a = ast.literal_eval(a) if isinstance(a, str) else a
    return [p["fullname"] for p in a]


# ---------------- ICLR 2020+: proceedings.iclr.cc listing joined with the virtual-site JSON ----------------
PROC = "https://proceedings.iclr.cc/"
proc_years = sorted({int(y) for y in re.findall(r'href="/paper_files/paper/(\d{4})"', get(PROC))})
for y in range(2020, max(proc_years + [2020]) + 1):
    vj = virtual_json("iclr.cc", "ICLR", y)
    proc = {}
    if y in proc_years:
        url = f"{PROC}paper_files/paper/{y}"
        proc = {title_key(clean(t)): (urljoin(url, u), clean(t)) for u, t in
                re.findall(r'<a title="paper title" href="([^"]+)">(.*?)</a>', get(url), re.S)}
    hits = 0
    for k in proc.keys() | vj.keys():
        x = vj.get(k, {})
        title = proc[k][1] if k in proc else x["name"]
        if not matches(title, x.get("abstract") or ""):
            continue
        f = proc_page(proc[k][0]) if k in proc else {}
        records.append(record(source="iclr", title=title, year=y, venue="ICLR", track="main", venue_name=f"ICLR {y}",
                              url=proc[k][0] if k in proc else f"https://iclr.cc{x.get('virtualsite_url', '')}",
                              authors=f.get("authors") or authors_of(x), abstract=f.get("abstract") or x.get("abstract") or "",
                              pdf_url=f.get("pdf_url", ""), doi=f.get("doi", ""), openreview_id=orid(x.get("paper_url")),
                              ids={"in_proceedings": k in proc, "in_virtual_json": k in vj, "decision": x.get("decision") or ""}))
        hits += 1
    row("ICLR", y, "main", len(proc.keys() | vj.keys()), hits, f"{PROC}paper_files/paper/{y}" if proc else f"https://iclr.cc/static/virtual/data/iclr-{y}-orals-posters.json",
        f"union of proceedings.iclr.cc listing ({len(proc)} titles) and iclr.cc virtual-site JSON of accepted orals/posters "
        f"({len(vj)} unique, {sum(bool(x.get('abstract')) for x in vj.values())} with abstract), {len(proc.keys() & vj.keys())} in both (JSON-only entries include journal-track presentations and titles spelled differently); "
        "title+abstract match where the JSON has the abstract, else title")

# ---------------- ICLR 2018-2019: iclr.cc schedule (titles), abstract from the event page ----------------
for y in (2018, 2019):
    url = f"https://iclr.cc/Conferences/{y}/Schedule"
    cards = re.findall(r'data-event-id="(\d+)">\s*<div class="maincard[^"]*" id="maincard_\d+">\s*'
                       r"<div class='pull-right maincardHeader maincardType'>([^<]*)</div>.*?<div class=\"maincardBody\">(.*?)</div>"
                       r'.*?<div class="maincardFooter">(.*?)</div>', get(url), re.S)
    # 2018 had a workshop track with posters; in 2019 "Workshop" cards are the workshops themselves, not papers
    kinds = {"Poster": "main", "Oral": "main", **({"Workshop": "workshop"} if y == 2018 else {})}
    papers = {}
    for eid, kind, title, auth in cards:
        if kind in kinds:
            papers.setdefault((kinds[kind], title_key(title)), (eid, clean(title), [clean(a) for a in auth.split("&middot;")]))
    for track in sorted(set(kinds.values())):
        items = [v for (t, _), v in papers.items() if t == track]
        hits = 0
        for eid, title, auth in items:
            if matches(title):
                ev = f"{url}?showEvent={eid}"
                h = get(ev)
                ab = re.search(r'<div class="abstractContainer">(.*?)</div>', h, re.S)
                fo = re.search(r'href="(https?://openreview\.net/(?:forum|pdf)\?id=[^"]+)"', h)
                records.append(record(source="iclr", title=title, year=y, venue="ICLR", track=track, venue_name=f"ICLR {y}",
                                      url=ev, authors=auth, abstract=ab[1] if ab else "", openreview_id=orid(fo[1] if fo else "")))
                hits += 1
        row("ICLR", y, track, len(items), hits, url, "iclr.cc schedule, unique poster/oral titles; title match"
            + ("; accepted were 337 (main), listing may lack withdrawn/no-show papers" if y == 2018 and track == "main" else "")
            + ("; 500 accepted, a few may be missing from the schedule" if y == 2019 else ""))

# ---------------- ICLR 2013-2016: iclr.cc archive pages ----------------
A = "https://iclr.cc/archive/"
ARCHIVE = [(2013, A + "2013/conference-proceedings.html", "main"), (2013, A + "2013/workshop-proceedings.html", "workshop"),
           (2014, A + "2014/conference-proceedings/", "main"), (2014, A + "2014/workshop-proceedings/", "workshop"),
           (2015, A + "www/doku.php%3Fid=iclr2015:accepted-main.html", None),
           (2016, A + "www/doku.php%3Fid=iclr2016:accepted-main.html", "main"), (2016, A + "www/2016.html", None)]
seen = set()
for y, url, fixed in ARCHIVE:
    h = get(url)
    if y == 2013:  # Google Sites page without paper links: every text line is scanned, the count is not known
        lines = {clean(l) for l in re.split(r"<(?:p|br|div|li)\b[^>]*>", h)}
        hits = [l for l in lines if 15 < len(l) < 300 and matches(l)]
        for l in hits:
            records.append(record(source="iclr", title=l, year=y, venue="ICLR", track=fixed, venue_name="ICLR 2013", url=url,
                                  ids={"note": "text line of the archive page; title may include author names"}))
        row("ICLR", y, fixed, None, len(hits), url, "archive page without paper links: text lines scanned, paper count unknown; DBLP covers")
        continue
    counts = {}
    for part in re.split(r"(?=<h[1-4]\b)", h):
        head = clean((re.match(r"<h[1-4][^>]*>(.*?)</h[1-4]>", part, re.S) or [None, ""])[1])
        track = fixed or ("workshop" if re.search("workshop", head, re.I) else "main")
        if fixed is None and y == 2016 and track == "main":
            continue  # www/2016.html is read for its workshop track only
        for u, t in re.findall(r'<a [^>]*href="(https?://(?:[\w-]+\.)?(?:arxiv\.org/abs|openreview\.net)[^"]*)"[^>]*>([^<]{15,})</a>', part):
            key = (y, track, title_key(t))
            if key in seen:
                continue
            seen.add(key)
            counts[track] = counts.get(track, [0, 0])
            counts[track][0] += 1
            if matches(t):
                counts[track][1] += 1
                ax = re.search(r"arxiv\.org/abs/([\w.]+)", u)
                records.append(record(source="iclr", title=t, year=y, venue="ICLR", track=track, venue_name=f"ICLR {y}", url=u,
                                      arxiv_id=ax[1] if ax else ""))
    for track, (n, m) in counts.items():
        row("ICLR", y, track, n, m, url, "iclr.cc archive page, linked titles; title match")
row("ICLR", 2017, "main", None, None, "https://openreview.net/group?id=ICLR.cc/2017/conference",
    "ICLR 2017 conference and workshop track are listed only on OpenReview: not reached; DBLP covers the titles")
row("ICLR", None, "workshop", None, None, "", "ICLR workshop track 2017 and 2019+ and all ICLR workshops are OpenReview-only: not reached "
    "(except workshops that publish in PMLR, see pmlr.py)")

# ---------------- TMLR ----------------
url = "https://jmlr.org/tmlr/papers/"
items = re.findall(r'<li class="item([^"]*)">\s*<h4><a [^>]*href="([^"]+)"><b>(.*?)</b></a></h4>\s*<p><i>(.*?)</i>,\s*\w+ (\d{4})', get(url), re.S)
by_year = {}
for cls, u, t, auth, y in items:
    by_year.setdefault(int(y), []).append((cls, u, t, auth))
for y, its in sorted(by_year.items()):
    hits = 0
    for cls, u, t, auth in its:
        if matches(clean(t)):
            i = orid(u)
            records.append(record(source="tmlr", title=t, year=y, venue="TMLR", track="journal", venue_name="Transactions on Machine Learning Research",
                                  url=f"https://openreview.net/forum?id={i}", authors=[a.strip() for a in clean(auth).split(",")],
                                  pdf_url=f"https://openreview.net/pdf?id={i}", openreview_id=i, ids={"certifications": cls.split()}))
            hits += 1
    row("TMLR", y, "journal", len(its), hits, url, "jmlr.org/tmlr accepted papers (titles only; abstracts are OpenReview-only, left empty); title match")
n_li = get(url).count('<li class="item')
assert n_li == len(items), f"TMLR: {n_li} entries but {len(items)} parsed"

# ---------------- COLM ----------------
for y in range(2024, 2030):
    vj = virtual_json("colm.cc", "COLM", y)
    page = f"https://colmweb.org/{y}/AcceptedPapers.html"
    try:
        html_list = {title_key(clean(t)): (u, clean(t), clean(a)) for u, t, a in re.findall(
            r'<a href="(https://openreview\.net/forum\?id=[^"]+)">(.*?)</a>\s*<br/>\s*<em>(.*?)</em>', get(page), re.S)} if y < 2026 else {}
    except urllib.error.HTTPError as e:  # 404: no accepted-papers page that year
        if e.code != 404:
            raise
        html_list = {}
    if not vj and not html_list:
        break
    hits = 0
    for k in html_list.keys() | vj.keys():
        x = vj.get(k, {})
        u, t, a = html_list.get(k, ("", x.get("name", ""), ""))
        if not matches(t):
            continue
        ab, vurl = "", ""
        if x.get("virtualsite_url"):  # the colm.cc poster page carries the abstract
            vurl = "https://colm.cc" + x["virtualsite_url"]
            m = re.search(r'<div class="abstract-text-inner">(.*?)</div>', get(vurl), re.S)
            ab = m[1] if m else ""
        records.append(record(source="colm", title=t, year=y, venue="COLM", track="main", venue_name=f"COLM {y}", url=u or vurl,
                              authors=authors_of(x) if x else [s.strip() for s in a.split(",")], abstract=ab, openreview_id=orid(u)))
        hits += 1
    row("COLM", y, "main", len(html_list.keys() | vj.keys()), hits, page if html_list else "", f"union of colmweb.org accepted papers page ({len(html_list)}) and colm.cc virtual-site JSON ({len(vj)}), "
        f"{len(html_list.keys() & vj.keys())} in both (titles spelled differently in the two sources count twice); title match (no abstracts listed), abstract from the colm.cc poster page where one exists")
row("COLM", None, "workshop", None, None, "", "COLM workshop papers are OpenReview-only: not reached")
save("iclr_tmlr_colm", records, coverage)
