"""LREC Workshops on the Representation and Processing of Sign Languages, 2004-2018, from the sign-lang@LREC Anthology.
From 2020 on the workshop is in the ACL Anthology (acl_anthology.py). Only the workshop papers are taken, not the
"Selected LREC Papers" of the main conference that the same pages list (those are in the ACL Anthology as LREC)."""
import re
from urllib.parse import urljoin

from common import get, record, save

BASE = "https://www.sign-lang.uni-hamburg.de/lrec/pub/"


def meta(h, name):
    return re.findall(rf'<meta name="{name}" content="([^"]*)"', h)


records, coverage = [], []
for yy in ("04", "06", "08", "10", "12", "14", "16", "18"):
    url = f"{BASE}{yy}.html"
    h = get(url)
    name = re.search(r'id="signlang".*?aria-label="([^"]*?) \(opens new tab\)"', h)[1]
    # sign-lang workshop papers only; the pages also list selected papers of LREC and of other LREC workshops (e.g. BUCC)
    ws = re.split(r"<h[23]", h.split("<h3>sign-lang@LREC Papers</h3>")[1])[0]
    stated = re.search(r"(\d+) sign-lang papers", get("https://www.sign-lang.uni-hamburg.de/lrec/").split(name[:60])[1])
    for href in re.findall(r'<li class="doc"><div class="doc_title"><a href="([^"]+)"', ws):
        p = get(urljoin(url, href))
        title, = meta(p, "citation_title")
        authors = [" ".join(reversed(a.split(", ", 1))) for a in meta(p, "citation_author")]
        doi = meta(p, "citation_doi")
        records.append(record(source="signlang_lrec", title=title, year=2000 + int(yy), venue="Sign-Lang@LREC", track="workshop",
                              venue_name=name, url=urljoin(url, href), authors=authors,
                              abstract=(meta(p, "citation_abstract") or [""])[0],
                              pdf_url=(meta(p, "citation_pdf_url") or [""])[0], doi=doi[0] if doi else "",
                              all_volume=True))
    n = sum(r["year"] == 2000 + int(yy) for r in records)
    note = "" if stated and int(stated[1]) == n else f"anthology index states {stated and stated[1]} papers"
    coverage.append(dict(venue="Sign-Lang@LREC", year=2000 + int(yy), track="workshop", listed=n, matched=n, url=url, note=note))
save("signlang_lrec", records, coverage)
