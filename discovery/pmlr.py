"""PMLR (proceedings.mlr.press): every volume is scanned. ICML and AISTATS are main; volumes whose index title or page
header names ICML, NeurIPS/NIPS, ICLR or AISTATS are that venue's workshop (or demo/competition) track; all other
volumes are kept as venue "PMLR-other" (this includes co-located workshops that do not name their host, e.g. UniReps, ML4H).
Listings have no abstracts: title match, then the paper page of each candidate."""
import re
from urllib.parse import urljoin
from common import clean, get, matches, record, save

HOME = "https://proceedings.mlr.press/"
VENUES = [("ICML", r"\bICML\b|International Conference on Machine Learning(?! and)"), ("NeurIPS", r"\bNeurIPS\b|\bNIPS\b|Neural Information Processing Systems"),
          ("ICLR", r"\bICLR\b|Learning Representations"), ("AISTATS", r"\bAISTATS\b|Artificial Intelligence and Statistics")]


def classify(title, header):
    main = re.fullmatch(r"(?:Proceedings of )?(ICML|AISTATS) \d{4}(?: Proceedings)?|(?:Pre-p|P)roceedings of AISTATS \d{4}", title.strip())
    if main:
        return ("ICML" if "ICML" in title else "AISTATS"), "main"
    for v, rx in VENUES:
        if re.search(rx, title + " " + header):
            return v, "demo" if re.search(r"Demonstration|Competition", title + " " + header) else "workshop"
    return "PMLR-other", "main"


def paper(url, title, year, venue, track, vname):
    h = get(url)
    meta = lambda k: re.findall(rf'<meta name="citation_{k}" content="([^"]*)"', h)
    ab = re.search(r'<div id="abstract" class="abstract">(.*?)</div>', h, re.S)
    return record(source="pmlr", title=(meta("title") or [title])[0], year=year, venue=venue, track=track, venue_name=vname,
                  url=url, authors=meta("author"), abstract=ab[1] if ab else "", pdf_url=(meta("pdf_url") or [""])[0],
                  doi=(meta("doi") or [""])[0])


records, coverage = [], []
index = re.findall(r'<li><a href="([rv]\d+)"><b>[^<]*</b></a>([^<]*)', get(HOME))
for vol, vtitle in index:
    url = f"{HOME}{vol}/"
    h = get(url)
    header = clean((re.findall(r"<h2>(.*?)</h2>", h, re.S) or [""])[0])
    yrs = re.findall(r"\b(?:19[89]\d|20[0-3]\d)\b", header) or re.findall(r"\b(?:19[89]\d|20[0-3]\d)\b", vtitle)
    year = int(yrs[-1]) if yrs else 0
    venue, track = classify(clean(vtitle), header)
    items = [(urljoin(url, u), clean(t)) for t, u in re.findall(
        r'<p class="title">(.*?)</p>.*?<a href="([^"]+?\.html)">abs</a>', h, re.S)]
    n_div = h.count('class="paper"')
    hits = [paper(u, t, year, venue, track, f"{clean(vtitle)} (PMLR {vol})") for u, t in items if matches(t)]
    records += hits
    note = "title match; abstracts from paper pages of candidates"
    if n_div != len(items):
        note += f"; {n_div} paper entries but {len(items)} with an abs link"
    if len(items) < 10:
        note += "; few papers, check"
    if not year:
        note += "; year not found"
    ty = re.findall(r"\b(?:19[89]\d|20[0-3]\d)\b", vtitle)
    if ty and int(ty[-1]) != year:
        note += f"; index title says {ty[-1]}, volume header says {year} (header used)"
    coverage.append(dict(venue=venue, year=year, track=track, listed=len(items), matched=len(hits), url=url,
                         note=f"{vol}: {clean(vtitle)} | {header[:150]} | {note}"))
coverage.append(dict(venue="ICML", year=None, track="main", listed=None, matched=None, url="",
                     note="ICML 1980-2012 main proceedings are not on PMLR (first ICML volume is v28, 2013); titles are covered by DBLP"))
save("pmlr", records, coverage)
