"""CVF open access: CVPR, ICCV, WACV, ACCV (main, findings, demos, workshops) and the ECCV 2018 workshops."""
import html as htmllib
import re
import sys
import urllib.error
from urllib.parse import quote, urljoin

from common import clean, get, matches, record, save

BASE = "https://openaccess.thecvf.com/"
# Workshops wholly about sign language: every paper is taken.
SIGN_WORKSHOP = re.compile(r"sign language|SLRTP", re.I)


def absolute(base, href):
    """Absolute, URL-safe link: some hrefs hold spaces or entities, which urllib refuses."""
    return quote(urljoin(base, htmllib.unescape(href)), safe=":/?=&%#~")


def links(html, url):
    """(absolute url, text) of every link in the content part of a page."""
    body = html[max(0, html.find('id="content"')):]
    return [(absolute(url, u), clean(t)) for u, t in
            re.findall(r"""<a [^>]*?href=["']([^"'#]+)["'][^>]*>(.*?)</a>""", body, re.S)]


def papers(html, url):
    """{paper url: (title, authors, pdf url)} of a listing page."""
    out = {}
    for block in re.split(r'<dt class="ptitle">', html)[1:]:
        m = re.search(r"""<a href=["']([^"']+)["']>(.*?)</a>""", block, re.S)
        if not m:
            raise ValueError(f"unreadable entry on {url}: {block[:200]}")
        pdf = re.search(r"""href=["']([^"']+\.pdf)["']>\s*pdf""", block)
        out[absolute(url, m[1])] = (clean(m[2]), re.findall(r'name="query(?:_author)?" value="([^"]*)"', block),
                                    absolute(url, pdf[1]) if pdf else "")
    return out


def volume(url):
    """Papers of a volume, over all its day pages, and a note when the day pages and "All Papers" disagree."""
    html = get(url)
    found = papers(html, url)
    days = {u for u, _ in links(html, url) if "?day=" in u}
    if not days:
        return found, ""
    per_day, every = {}, {}
    for u in sorted(days):
        (every if u.endswith("day=all") else per_day).update(papers(get(u), u))
    note = f"day pages list {len(per_day)}, All Papers lists {len(every)}" if every and per_day.keys() != every.keys() else ""
    return {**found, **per_day, **every}, note


def detail(url, title, authors, pdf):
    """Record fields from the paper page. Falls back to the listing when the page is gone."""
    try:
        h = get(url)
    except urllib.error.HTTPError as e:
        print(f"paper page {e.code}: {url}", file=sys.stderr)
        return dict(title=title, authors=authors, pdf_url=pdf)
    abstract = re.search(r'<div id="abstract"[^>]*>(.*?)</div>', h, re.S)
    meta = re.findall(r'<meta name="citation_author" content="([^"]*)"', h)
    names = [" ".join(reversed(a.split(", ", 1))) for a in meta]
    arxiv = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", h)
    doi = re.search(r"doi\.org/(10\.[^\"'<>\s]+)", h)
    return dict(title=title, authors=authors or names, pdf_url=pdf, abstract=abstract[1] if abstract else "",
                arxiv_id=arxiv[1] if arxiv else "", doi=doi[1] if doi else "")


def volumes():
    """(venue, year, track, workshop name, url) of every volume linked from the two menus."""
    for menu in ("menu", "menu_other.html"):
        for url, _ in links(get(BASE + menu), BASE + menu):
            m = re.fullmatch(re.escape(BASE) + r"([A-Z]+)(\d{4})(?:_(workshops|findings|demos))?(?:/menu)?(?:\.py)?", url)
            if not m or (m[1] == "ECCV" and not m[3]):  # ECCV main is harvested from ECVA
                continue
            if m[3] != "workshops":
                yield m[1], int(m[2]), {"demos": "demo", None: "main"}.get(m[3], m[3]), "", url
                continue
            for w, name in links(get(url), url):
                if "_workshops/" in w and "menu" not in w:
                    yield m[1], int(m[2]), "workshop", name, w


def main():
    records, coverage = [], []
    for venue, year, track, name, url in volumes():
        row = dict(venue=venue, year=year, track=track, name=name, listed=0, matched=0, url=url, note="")
        coverage.append(row)
        try:
            found, row["note"] = volume(url)
        except (OSError, ValueError) as e:
            row.update(listed=None, note=f"could not be read: {e}")
            continue
        whole = bool(SIGN_WORKSHOP.search(name))
        hits = {u: p for u, p in found.items() if whole or matches(p[0])}
        row.update(listed=len(found), matched=len(hits))
        if not found:
            row["note"] = "page lists no papers"
        for u, p in hits.items():
            records.append(record(source="cvf", year=year, venue=venue, track=track, url=u, all_volume=whole,
                                  venue_name=name or f"{venue} {year}" + (f" {track}" if track != "main" else ""),
                                  **detail(u, *p)))
        print(venue, year, track, name, len(found), len(hits), row["note"], file=sys.stderr, flush=True)
    save("cvf", records, coverage)


if __name__ == "__main__":
    main()
