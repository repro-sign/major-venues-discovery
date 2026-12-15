"""NeurIPS proceedings (papers.nips.cc), every year, main conference plus Datasets and Benchmarks, Position Paper and
Creative AI tracks; 2021 Datasets and Benchmarks from its own site. Title match on the listing, then the paper page."""
import re
from urllib.parse import urljoin
from common import clean, get, matches, record, save

HOME = "https://papers.nips.cc/"
DB21 = "https://datasets-benchmarks-proceedings.neurips.cc/paper/2021"
TRACKS = {"Datasets_and_Benchmarks": "datasets"}  # everything else counts as main; venue_name keeps the track name


def listing(url):
    """[(paper url, title, track suffix)] of a year or volume page."""
    h = get(url)
    return [(urljoin(url, u), clean(t), suf or "Conference") for u, suf, t in
            re.findall(r'<a title="paper title" href="([^"]+?-Abstract(?:-(\w+))?\.html)">(.*?)</a>', h, re.S)]


def paper(url, title, year, track_name, track):
    h = get(url)
    meta = lambda k: re.findall(rf'<meta name="citation_{k}" content="([^"]*)"', h)
    ab = re.search(r'<p class="paper-abstract">(.*?)</section>', h, re.S) or re.search(r"<h4>Abstract</h4>(.*?)</div>", h, re.S)
    authors = [" ".join(reversed(a.split(", ", 1))) for a in meta("author")]
    return record(source="neurips", title=meta("title")[0] if meta("title") else title, year=year, venue="NeurIPS", track=track,
                  venue_name=f"NeurIPS {year} {track_name}", url=url, authors=authors, abstract=ab[1] if ab else "",
                  pdf_url=(meta("pdf_url") or [""])[0], doi=(meta("doi") or [""])[0])


records, coverage = [], []
years = sorted({int(y) for y in re.findall(r'href="/paper_files/paper/(\d{4})"', get(HOME))})
for y in years:
    url = f"{HOME}paper_files/paper/{y}"
    vols = [url] + [urljoin(url, v) for v in sorted(set(re.findall(rf'href="(/paper_files/paper/{y}/vol[^"]+)"', get(url))))]
    papers = {u: (t, s) for v in vols for u, t, s in listing(v)}
    groups = {}
    for u, (t, s) in papers.items():
        groups.setdefault(s, []).append((u, t))
    if y == 2021:
        groups["Datasets_and_Benchmarks"] = [(u, t) for u, t, _ in listing(DB21)]
    for s, items in sorted(groups.items()):
        track = next((v for k, v in TRACKS.items() if s.startswith(k)), "main")
        name = "Main Conference" if s == "Conference" else s.replace("_", " ").replace("round1", "").strip()
        hits = [paper(u, t, y, name, track) for u, t in items if matches(t)]
        records += hits
        note = "title match; abstracts from paper pages of candidates" + ("" if len(items) > 20 else "; few papers, check")
        coverage.append(dict(venue="NeurIPS", year=y, track=track, listed=len(items), matched=len(hits),
                             url=DB21 if y == 2021 and track == "datasets" else url, note=f"{name}: {note}"))
save("neurips", records, coverage)
