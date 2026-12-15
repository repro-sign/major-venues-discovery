"""SLRTP (Sign Language Recognition, Translation and Production) workshops, every edition, from the workshop sites.
Editions are discovered from the 2020 site's "Later editions" bar and the 2025 site's "Previous editions" page.
Full papers in the Springer (ECCV) or CVF (CVPR) proceedings get the official link, PDF and abstract."""
import json, re
from urllib.parse import quote, urljoin

from common import clean, get, record, save, title_key


def meta(h, name):
    return [clean(x) for x in re.findall(rf'<meta name="{name}" content="([^"]*)"', h)]


def official(url):
    """Fields from an official proceedings page (CVF or Springer); both carry Highwire citation_* tags."""
    h = get(url)
    ab = re.search(r'<div id="abstract"[^>]*>(.*?)</div>|id="Abs1-content">(.*?)</div>', h, re.S)
    return dict(url=url, pdf_url=(meta(h, "citation_pdf_url") or [""])[0], doi=(meta(h, "citation_doi") or [""])[0],
                abstract=ab[1] or ab[2] if ab else (meta(h, "dc.description") or [""])[0],
                authors=[" ".join(reversed(a.split(", ", 1))) for a in meta(h, "citation_author")])


def crossref(title, book):
    """DOI of the exact title in a container whose name contains `book`, looked up on Crossref; "" when none."""
    q = "https://api.crossref.org/works?rows=5&select=DOI,title,container-title&query.bibliographic=" + quote(title)
    for it in json.loads(get(q))["message"]["items"]:
        if title_key(it.get("title", [""])[0]) == title_key(title) and book in " ".join(it.get("container-title", [])):
            return it["DOI"]
    return ""


def springer(title, book):
    """Official Springer chapter fields of a title; {} when Crossref has no exact match in `book`."""
    doi = crossref(title, book)
    return official("https://link.springer.com/chapter/" + doi) if doi else {}


def people(s):
    """'A (Univ, X), B (Y)' -> [A, B]"""
    return [a.strip() for a in re.sub(r"\([^)]*\)", "", clean(s)).split(",") if a.strip()]


def run():
    records, coverage = [], []
    # 2020, ECCV: full papers (LNCS, ECCV 2020 Workshops) and extended abstracts (site only).
    url = "https://www.slrtp.com/"
    h = get(url)
    later = {y: u for u, y in re.findall(r'href="(https://[^"]+)">\[(\d{4}) Edition\]', h)}
    assert "ECCV 2020" in h and later, "slrtp.com no longer shows the 2020 site"
    sec = h[h.index('id="papers"'):h.index('id="organizers"')]
    n = {"workshop": 0, "workshop-nonarchival": 0, "springer": 0}
    for pdf, title, auth in re.findall(r'<a href="(papers/[^"]+\.pdf)"[^>]*>\s*<b[^>]*>(.*?)</b>\s*<br>\s*<i[^>]*>(.*?)</i>', sec, re.S):
        title = re.sub(r"^\[[^\]]*\]\s*", "", clean(title))  # "[Best Paper Award] ..."
        track = "workshop" if "/full_papers/" in pdf else "workshop-nonarchival"
        f = dict(url=url, pdf_url=urljoin(url, pdf), authors=people(auth))
        if track == "workshop":
            off = springer(title, "ECCV 2020 Workshops")
            n["springer"] += bool(off)
            f.update({k: v for k, v in off.items() if v and k != "authors"})
        n[track] += 1
        records.append(record(source="slrtp", title=title, year=2020, venue="SLRTP", track=track, all_volume=True,
                              venue_name="SLRTP 2020: Sign Language Recognition, Translation and Production Workshop (at ECCV 2020)", **f))
    for t in n:
        if t != "springer":
            note = (f"{n['springer']} of {n[t]} matched to Springer LNCS (ECCV 2020 Workshops) via Crossref; others keep the site PDF"
                    if t == "workshop" else "extended abstracts, PDFs on the workshop site only")
            coverage.append(dict(venue="SLRTP", year=2020, track=t, listed=n[t], matched=n[t], url=url, note=note))

    # 2022, ECCV: no paper track. Challenge and invited talks only, held jointly with the ChaLearn CSLR workshop.
    u22 = later["2022"]
    h = get(u22)
    assert "ECCV 2022" in h and "Accepted Papers" not in h
    coverage.append(dict(venue="SLRTP", year=2022, track="workshop", listed=0, matched=0, url=u22,
                         note="no paper track: challenge (BOBSL, BSL Corpus) and invited talks only; held as part 2 of the "
                              "joint 'Sign Language Understanding Workshop' with the ChaLearn CSLR workshop, whose papers "
                              "are in other_workshops"))

    # 2025, CVPR: accepted papers from the schedule page; most link to CVF open access.
    u25 = later["2025"]
    assert "CVPR 2025" in get(u25)
    eds = get(urljoin(u25, "editions/"))
    assert set(re.findall(r"edition @ (\w+ \d{4})", eds)) == {"ECCV 2020", "ECCV 2022"}, "new edition listed"
    url = urljoin(u25, "schedule/")
    h = get(url)
    sec = h[h.index("Accepted Papers"):]
    stated = re.search(r"(\d+) papers were accepted", sec)
    listed = {clean(t) for t in re.findall(r"&bullet;\s*([^<]+?)\s*</", h[:h.index("Accepted Papers")])}
    cvf = "https://openaccess.thecvf.com/CVPR2025_workshops/SLRTP"
    in_cvf = {title_key(clean(t)) for t in re.findall(r'<dt class="ptitle"><br><a href="[^"]+">(.*?)</a>', get(cvf))}
    n = {"workshop": 0, "workshop-nonarchival": 0}
    seen = set()
    for title, link, auth in re.findall(r'<i>(.*?)</i>\s*<a href="([^"]+)"[^>]*>.*?<small class="author">(.*?)</small>', sec, re.S):
        title, link = clean(title), urljoin(url, link)
        f = dict(url=url, pdf_url=link if link.endswith(".pdf") else "", authors=people(auth))
        if "openaccess.thecvf.com" in link:
            f.update({k: v for k, v in official(link).items() if v and k != "authors"})
        track = "workshop" if title_key(title) in in_cvf else "workshop-nonarchival"
        n[track] += 1
        seen.add(title_key(title))
        records.append(record(source="slrtp", title=title, year=2025, venue="SLRTP", track=track, all_volume=True,
                              venue_name="The 3rd Workshop on Sign Language Recognition, Translation and Production (SLRTP 2025, at CVPR 2025)", **f))
    # An oral in the programme that the paper list leaves out: keep it, with the programme as evidence.
    for t in listed:
        if "sign" in t.lower() and title_key(t) not in seen and not t.startswith(("Team", "Challenge")):
            n["workshop-nonarchival"] += 1
            records.append(record(source="slrtp", title=t, year=2025, venue="SLRTP", track="workshop-nonarchival", url=url,
                                  all_volume=True, venue_name="The 3rd Workshop on Sign Language Recognition, Translation and Production (SLRTP 2025, at CVPR 2025)"))
    assert in_cvf <= seen, "CVF lists a paper the site does not"
    coverage += [
        dict(venue="SLRTP", year=2025, track="workshop", listed=n["workshop"], matched=n["workshop"], url=cvf,
             note=f"site says {stated and stated[1]} papers accepted; CVF open access has {len(in_cvf)} (incl. the challenge report)"),
        dict(venue="SLRTP", year=2025, track="workshop-nonarchival", listed=n["workshop-nonarchival"], matched=n["workshop-nonarchival"], url=url,
             note="accepted or presented papers not in CVF open access: BUTID has a site PDF only; 'Exploring Pose-based Sign "
                  "Language Translation' appears only as an oral in the programme, with no authors or link. "
                  "Challenge team entries are not separate papers. No 2026 edition is listed on the site.")]
    return records, coverage


if __name__ == "__main__":
    save("slrtp", *run())
