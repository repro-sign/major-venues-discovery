"""BMVC (and its predecessor, the Alvey Vision Conference 1987-89) from the official proceedings:
bmva-archive.org.uk up to 2021, the conference sites from 2022 on, the Wayback copy of the vanished bmvc2019.org."""
import json
import re
import sys
import urllib.error
from urllib.parse import urljoin

from common import clean, get, matches, record, save

B = "https://www.bmva-archive.org.uk/bmvc/"
W19 = "https://web.archive.org/web/20210121183154/https://bmvc2019.org/programme/detailed-programme/"


def A(href):
    """A paper link whose text is the title."""
    return r"""<a\s[^>]*?href\s*=\s*["']?(?P<href>""" + href + r""")["']?[^>]*>(?P<title>.*?)</a>"""


MODERN = (r'<strong>(?:<a href="(?P<href>[^"]+)">)?(?P<title>[^<]+)(?:</a>)?</strong><br />(?P<authors>[^<]*)<br />'
          r'(?:(?!</tr>).)*?href="(?P<pdf>[^"]+\.(?:pdf|zip))"(?:(?:(?!</tr>).)*?doi\.org/(?P<doi>10\.[^"]+))?')
# (year, track, listing urls, entry pattern)
SOURCES = [
    *[(y, "main", [f"{B}{y}/index.html"], A(r"avc-8\d-\d+\.pdf")) for y in (1987, 1988, 1989)],
    *[(y, "main", [f"{B}{y}/index.html"], A(r"bmvc-9\d-\d+\.html")) for y in range(1990, 1996)],
    (1996, "main", [B + "1996/index.html"], A(r"\w+_\d\.html")),
    (1997, "main", [B + "1997/papers/index.htm"], A(r"\d+/[\w.-]+\.htm")),
    (1998, "main", [B + "1998/title/index.htm"], A(r"\.\./papers/d\d+/h\d+\.htm")),
    (1999, "main", [B + "1999/contents.htm"], A(r"papers/\d+\.html")),
    (2000, "main", [B + "2000/contents.htm"], A(r"papers/p\d+\.html")),
    (2001, "main", [B + "2001/contents.html"], A(r"papers/\d+/index\.html")),
    (2002, "main", [B + "2002/contents.htm"], A(r"papers/\d+/index\.html")),
    (2003, "main", [B + "2003/table_of_contents.html"], A(r"papers/paper-\d+\.html")),
    (2004, "main", [B + "2004/BMVC_2004a.html"],
     r'<span style="font-style: italic;">(?P<title>.*?)</span>\s*<a href="(?P<href>abstracts/abstract_\d+\.html)"'),
    (2005, "main", [B + "2005/table_of_contents.html"], A(r"papers/paper-\d+\.html")),
    (2006, "main", [f"{B}2006/papers/Volume{i}.htm" for i in (1, 2, 3)], A(r"\d+\.html")),
    (2007, "main", [B + "2007/contents.html"], A(r"papers/paper-\d+\.html")),
    (2008, "main", [B + "2008/contents.html"], A(r"papers/\d+\.html")),
    (2009, "main", [B + "2009/index.html"], A(r"Papers/Paper\d+/Paper\d+\.html")),
    (2010, "main", [B + "2010/conference/index.html"], A(r"paper\d+/index\.html")),
    (2010, "workshop", [B + "2010/workshop/index.html"], A(r"paper\d+/index\.html")),
    (2011, "main", [B + "2011/index.html"], A(r"\./proceedings/paper\w+/index\.html")),
    (2012, "main", [B + "2012/toc.html"], A(r"BMVC/paper\d+/index\.html")),
    (2012, "workshop", [B + "2012/workshop.html"], A(r"WS/paper\d+\.pdf")),
    (2013, "main", [B + "2013/ToC.html"], A(r"Papers/paper\d+/index\.html")),
    (2013, "workshop", [B + "2013/workshop.html"], A(r"Workshop/\d+\.pdf")),
    (2014, "main", [B + "2014/index.html"], A(r"papers/paper\d+/index\.html")),
    (2015, "main", [B + "2015/toc.html"], A(r"papers/paper\d+/index\.html")),
    (2015, "workshop", [f"{B}2015/{w}/index.html" for w in ("bmvw", "mvab", "diffcv", "cvppp")], A(r"papers/paper\d+/index\.html")),
    (2016, "main", [B + "2016/toc.html"], A(r"papers/paper\d+/index\.html")),
    (2017, "main", [B + "2017/toc.html"], A(r"papers/paper\d+/index\.html")),
    *[(2018, t, [B + "2018/index.html"], r'<td class="tgp1-a0td">\s*\d+\.\s*</td>\s*<td class="tgp1-a0td">(?P<title>.*?)<br>'
       r'\s*<i class="tgp1-c9cr">(?P<authors>.*?)</i>(?:(?!</tr>).)*?href="(?P<href>contents/' + p + r'/\d+\.pdf)"')
      for t, p in (("main", "papers"), ("workshop", r"workshops/\w+"))],
    (2019, "main", [W19], A(r"[^\"']*wp-content/uploads/papers/\d+-paper\.pdf")),
    (2020, "main", [B + "2020/programme/accepted-papers/"], MODERN),
    (2021, "main", [B + "2021/programme/accepted-papers/"], MODERN),
    (2022, "main", ["https://bmvc2022.mpi-inf.mpg.de/"], MODERN),
    (2023, "main", ["https://www.bmvc2023.org/proceedings/"], MODERN),
    (2023, "workshop", ["https://www.bmvc2023.org/workshops"], MODERN),
    (2024, "main", ["https://bmvc2024.org/proceedings/conference-proceedings/"], MODERN),
    (2024, "workshop", ["https://bmvc2024.org/proceedings/workshop-proceedings/"], MODERN),
    (2025, "main", ["https://bmvc2025.bmva.org/proceedings/conference-proceedings/"], MODERN),
    (2025, "workshop", ["https://bmvc2025.bmva.org/proceedings/workshop-proceedings/"], MODERN),
]


def detail(url):
    """Abstract, pdf, doi and authors from a paper page (formats vary by year; best effort)."""
    try:
        h = get(url)
    except urllib.error.HTTPError as e:
        print(f"paper page {e.code}: {url}", file=sys.stderr)
        return {}
    a = re.search(r'<h2 id="abstract">Abstract</h2>(.*?)<(?:h2|div|p class)', h, re.S)  # 2024 on; older pages have none
    pdf = re.search(r"""href\s*=\s*["']?((?![^"'\s>]*abstract)[^"'\s>]+\.pdf)""", h, re.I)  # not the extended abstract
    doi = re.search(r"(10\.5244/[^\"'<\s]+)", h)
    au = re.search(r"Authors?:\s*(.*?)\s*(?:Views?|DOI|Session):", clean(h))  # 1990s-2011 "Title: / Authors:" tables
    return dict(abstract=clean(a[1]) if a else "", pdf_url=urljoin(url, pdf[1]) if pdf else "",
                doi=doi[1] if doi else "", authors=names(au[1]) if au else [])


def virtual_abstracts(year):
    """2020-21 virtual sites: {paper number: abstract} from the papers.json behind "Browse Papers"."""
    papers = json.loads(get(f"{B}{year}/conference/papers/papers.json"))
    return {p["id"].rsplit("id", 1)[1]: p["content"].get("abstract", "") for p in papers}


def names(s):
    """Listing authors: "A (Affil), B and C" or "A*, Affil; B, Affil" (2018) or "A (Affil); B (Affil)"."""
    s = re.sub(r"\([^)]*\)", "", clean(s))
    parts = [p.split(",")[0] for p in s.split(";")] if ";" in s else re.split(r",| and ", s)
    return [p.strip(" *)") for p in parts if p.strip(" *)")]


def main():
    records, coverage = [], []
    for year, track, urls, pat in SOURCES:
        venue_name = f"{'AVC' if year < 1990 else 'BMVC'} {year}" + (" workshops" if track == "workshop" else "")
        row = dict(venue="BMVC", year=year, track=track, listed=0, matched=0, url=" ".join(urls), note="")
        coverage.append(row)
        found = {}
        try:
            for u in urls:
                for m in re.finditer(pat, get(u), re.S | re.I):
                    url = urljoin(u, m.groupdict().get("href") or m["pdf"])
                    if clean(m["title"]) and url not in found:
                        found[url] = (m, u)
        except OSError as e:
            row.update(listed=None, note=f"could not be read: {e}")
            continue
        hits = {url: (m, u) for url, (m, u) in found.items() if matches(clean(m["title"]))}
        row.update(listed=len(found), matched=len(hits))
        if year < 1990:
            row["note"] = "Alvey Vision Conference, the predecessor of BMVC"
        if year == 2019:
            row["note"] = "bmvc2019.org is gone; read from the Wayback Machine copy"
        for url, (m, u) in hits.items():
            g = m.groupdict()
            f = dict(pdf_url=urljoin(u, g["pdf"]) if g.get("pdf") else "", doi=g.get("doi") or "",
                     authors=names(g.get("authors") or ""))
            if year in (2020, 2021):
                f["abstract"] = virtual_abstracts(year).get(re.search(r"(\d+)\.\w+$", url)[1], "")
            elif url.endswith(".pdf"):
                f["pdf_url"] = f["pdf_url"] or url
            else:
                d = detail(url)
                f.update({k: v for k, v in d.items() if v and not f.get(k)}, abstract=d.get("abstract", ""))
            records.append(record(source="bmvc", title=m["title"], year=year, venue="BMVC", track=track, url=url,
                                  venue_name=venue_name, **f))
        print("BMVC", year, track, len(found), len(hits), file=sys.stderr, flush=True)
    save("bmvc", records, coverage)


if __name__ == "__main__":
    main()
