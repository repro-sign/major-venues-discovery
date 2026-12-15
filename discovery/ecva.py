"""ECVA open access (www.ecva.net/papers.php): ECCV main conference, 2018 on.
ECCV workshop papers are not on ECVA (only in Springer LNCS); their titles come from DBLP."""
import re
import sys
import urllib.error
from urllib.parse import urljoin

from common import clean, get, matches, record, save

BASE = "https://www.ecva.net/papers.php"


def main():
    page = get(BASE)
    heads = list(re.finditer(r"ECCV (\d{4}) Papers\s*</button>", page))
    records, coverage = [], []
    for i, h in enumerate(heads):
        year = int(h[1])
        part = page[h.end():heads[i + 1].start() if i + 1 < len(heads) else len(page)]
        blocks = re.split(r'<dt class="ptitle">', part)[1:]
        hits = 0
        for b in blocks:
            m = re.search(r"""<a href=['"]?([^'"\s>]+)['"]?>(.*?)</a>""", b, re.S)
            if not m:
                raise ValueError(f"unreadable ECCV {year} entry: {b[:200]}")
            title = clean(m[2])
            if not matches(title):
                continue
            hits += 1
            url = urljoin(BASE, m[1])
            names = clean(re.search(r"<dd>(.*?)</dd>", b, re.S)[1])
            authors = ([" ".join(reversed(a.split(", ", 1))) for a in names.split(" and ")] if year == 2018  # 2018: "Last, First and ..."
                       else [a.strip(" *") for a in names.split(",")])
            pdf = re.search(r"""href=['"]?([^'"\s>]+\.pdf)['"]?>pdf""", b)
            doi = re.search(r"(10\.\d{4,}/[^\"'<>\s]+)\"?>DOI", b)
            abstract = ""
            try:
                d = get(url)
                a = re.search(r'<div id="abstract">(.*?)</div>', d, re.S)
                abstract = clean(a[1]).strip('"') if a else ""
                doi = doi or re.search(r"(10\.\d{4,}/[^\"'<>\s]+)\"?>DOI", d)
            except urllib.error.HTTPError as e:
                print(f"paper page {e.code}: {url}", file=sys.stderr)
            records.append(record(source="ecva", title=title, year=year, venue="ECCV", url=url, authors=authors,
                                  abstract=abstract, pdf_url=urljoin(BASE, pdf[1]) if pdf else "",
                                  doi=doi[1] if doi else "", venue_name=f"ECCV {year}"))
        coverage.append(dict(venue="ECCV", year=year, track="main", listed=len(blocks), matched=hits, url=BASE,
                             note="" if blocks else "page lists no papers"))
        print("ECCV", year, len(blocks), hits, file=sys.stderr, flush=True)
    if not any(c["year"] == 2026 for c in coverage):
        coverage.append(dict(venue="ECCV", year=2026, track="main", listed=None, matched=0, url=BASE,
                             note="not (yet) listed on ECVA papers.php"))
    save("ecva", records, coverage)


if __name__ == "__main__":
    main()
