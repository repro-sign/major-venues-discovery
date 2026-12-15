"""Other workshops and challenge tracks wholly about sign language at CV/ML venues, from their official pages:
ChaLearn LAP SLR (CVPR 2021), ChaLearn CSLR / sign spotting (ECCV 2022), MSLR (ICCV 2025, CVPR 2026), GenSign (CVPR 2026)
and the SLTAT editions not in the ACL Anthology. Editions without a reachable paper list get a coverage row with listed=None."""
import re, zlib
from urllib.parse import urljoin

from common import clean, get, record, save, title_key
from slrtp import crossref, official, people, springer

records, coverage = [], []


def pdf_text(b, npages):
    """Text of the first pages of a PDF: Flate streams, Tj/TJ operators, fonts mapped through their ToUnicode CMaps.
    shortcut: no support for object streams, Type3 fonts or non-Flate filters; enough for the SLTAT 2015 booklet."""
    objs = {int(m[1]): m[2] for m in re.finditer(rb"(?s)(?<![0-9])(\d+) 0 obj(.*?)endobj", b)}

    def stream(o):
        m = re.search(rb"(?s)stream\r?\n(.*)endstream", o)
        return zlib.decompressobj().decompress(m[1]) if m and b"FlateDecode" in o.split(b"stream")[0] else (m[1] if m else b"")

    def cmap(o):
        m = re.search(rb"/ToUnicode\s*(\d+) 0 R", o)
        if not m:
            return None
        s, mp = stream(objs[int(m[1])]), {}
        for blk in re.findall(rb"(?s)beginbfchar(.*?)endbfchar", s):
            for a, u in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blk):
                mp[int(a, 16)] = bytes.fromhex(u.decode()).decode("utf-16-be", "replace")
        for blk in re.findall(rb"(?s)beginbfrange(.*?)endbfrange", s):
            for a, z, u in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blk):
                mp.update({i: chr(int(u, 16) + i - int(a, 16)) for i in range(int(a, 16), int(z, 16) + 1)})
        return mp

    out = []
    for page in [o for o in objs.values() if re.search(rb"/Type\s*/Page[^s]", o)][:npages]:
        res = objs[int(re.search(rb"/Resources\s*(\d+) 0 R", page)[1])] if re.search(rb"/Resources\s*\d+ 0 R", page) else page
        f = re.search(rb"(?s)/Font\s*(<<.*?>>|\d+ 0 R)", res)[1]
        f = objs[int(f.split()[0])] if f.endswith(b"R") else f
        fonts = {k: (cmap(objs[int(n)]), b"Identity-H" in objs[int(n)]) for k, n in re.findall(rb"/(\w+)\s+(\d+) 0 R", f)}
        content = b"".join(stream(objs[int(n)]) for n in re.findall(rb"(\d+) 0 R", re.search(rb"/Contents\s*(\[[^\]]*\]|\d+ 0 R)", page)[1]))
        cur, text = (None, False), []
        for t in re.finditer(rb"/(\w+)\s+[\d.]+\s+Tf|\[(.*?)\]\s*TJ|(<[0-9A-Fa-f]*>|\((?:\\.|[^\\)])*\))\s*Tj|(T\*|Td|TD|Tm|ET)\b", content, re.S):
            if t[1]:
                cur = fonts.get(t[1], (None, False))
                continue
            if t[4]:
                text.append("\n")
                continue
            mp, two = cur
            for h, lit, num in re.findall(rb"<([0-9A-Fa-f]*)>|\(((?:\\.|[^\\)])*)\)|(-?[\d.]+)", t[2] or t[3]):
                if num:
                    text.append(" " if float(num) < -150 else "")
                    continue
                raw = bytes.fromhex(h.decode()) if h else re.sub(rb"\\(.)", rb"\1", lit)
                w = 2 if two else 1
                text.append("".join((mp.get(c, "?") if mp else chr(c)) for c in (int.from_bytes(raw[i:i + w], "big") for i in range(0, len(raw), w))))
        out.append(re.sub(r"\n+", "\n", "".join(text)))
    return out


def add(venue, year, track, title, name, **f):
    records.append(record(source="other_workshops", title=title, year=year, venue=venue, track=track, venue_name=name,
                          all_volume=True, **f))


def cover(venue, year, track, url, note="", listed=None):
    if listed is None and track != "skip":
        listed = sum(r["venue"] == venue and r["year"] == year and r["track"] == track and r["venue_name"].startswith(cover.name)
                     for r in records)
    coverage.append(dict(venue=venue, year=year, track=track.replace("skip", "workshop"), listed=listed, matched=listed,
                         url=url, note=note))


def cvf(venue, year, slug):
    """Every paper of a CVF open access workshop volume; returns its title and the set of title keys."""
    url = "https://openaccess.thecvf.com/" + slug
    h = get(url)
    name = clean(re.search(r'<div id="content">\s*<h3>(.*?)</h3>', h, re.S)[1])
    keys = set()
    for href, title in re.findall(r'<dt class="ptitle"><br><a href="([^"]+)">(.*?)</a>', h):
        add(venue, year, "workshop", title, name, **official(urljoin(url, href)))
        keys.add(title_key(title))
    cover.name = name
    return url, name, keys


# CVPR 2021: ChaLearn LAP Sign Language Recognition in the Wild (CVF), checked against the official programme.
url, name, keys = cvf("CVPR", 2021, "CVPR2021_workshops/ChaLearn")
prog = "https://chalearnlap.cvc.uab.cat/workshop/42/program/"
talks = {title_key(t) for t in re.findall(r'&quot;(.*?),?&quot;', get(prog))}
missing = sorted(t for t in talks if not any(k.startswith(t) for k in keys))  # programme shortens some titles
cover("CVPR", 2021, "workshop", url, f"programme {prog} has {len(talks)} paper talks; "
      + (f"{len(missing)} of them not in CVF (title differs or not published there)" if missing else "all in CVF"))

# ECCV 2022: ChaLearn "Open Challenges in Continuous Sign Language Recognition" (+ sign spotting challenge),
# part 1 of the joint Sign Language Understanding Workshop. Papers from the programme, official Springer chapters.
prog = "https://chalearnlap.cvc.uab.cat/workshop/50/program/"
h = get(prog)
name = "2022 Open Challenges in Continuous Sign Language Recognition Workshop at ECCV"
assert name in clean(h)
cover.name, n = name, 0
for title, auth in re.findall(r'(?:Challenge presentation|Winner track \d|Workshop paper).*?<strong>(.*?)</strong>\s*-\s*(.*?)</p>', h, re.S):
    f = dict(url=prog, authors=people(auth))
    off = springer(clean(title), "ECCV 2022 Workshops")
    n += bool(off)
    f.update({k: v for k, v in off.items() if v and k != "authors"})
    add("ECCV", 2022, "workshop", clean(title), name, **f)
cover("ECCV", 2022, "workshop", prog, f"challenge report, 2 winner papers and 1 workshop paper from the programme; "
      f"{n} matched to Springer LNCS (ECCV 2022 Workshops) via Crossref")

# ICCV 2025 and CVPR 2026: Multimodal Sign Language Recognition (all papers archival, per the sites' calls).
for venue, year, slug in (("ICCV", 2025, "ICCV2025_workshops/MSLR"), ("CVPR", 2026, "CVPR2026_workshops/MSLR")):
    url, name, _ = cvf(venue, year, slug)
    cover(venue, year, "workshop", url, "SignEval challenge report and entries included")

# CVPR 2026: GenSign. Proceedings track in CVF; the non-proceedings track only on the workshop site.
url, name, keys = cvf("CVPR", 2026, "CVPR2026_workshops/GenSign")
site = "https://genai4sl.github.io/"
h = get(site)
lst = h[h.index('class="accepted-papers-list"'):]
lst = lst[:lst.index("</ol>")]
for li in re.findall(r"<li>(.*?)</li>", lst, re.S):
    title = clean(re.search(r'class="accepted-paper-title">(.*?)</div>', li, re.S)[1])
    if "Non-Proceedings" not in li:
        assert title_key(title) in keys, title
        continue
    pdf = re.search(r'href="([^"]+\.pdf)"', li)
    add("CVPR", 2026, "workshop-nonarchival", title, name, url=site, pdf_url=urljoin(site, pdf[1]) if pdf else "",
        authors=people(re.search(r'class="accepted-paper-authors">(.*?)</div>', li, re.S)[1]))
cover("CVPR", 2026, "workshop", url)
cover("CVPR", 2026, "workshop-nonarchival", site, "non-proceedings track, listed on the workshop site; titles only, "
      "a few with a site PDF; includes two general gesture/motion papers (HandX, DyaDiT)")

# SLTAT: editions from the series history page.
hist = "https://sltat.cs.depaul.edu/"
h = get(hist)
for y in ("2011", "2013", "2015", "2017", "2019", "2022", "2023", "2025"):
    assert y in h, y
assert "2024" not in h and "2026" not in h, "new SLTAT edition on the history page"  # next listed is 2027 (10th)
# 2023, ICASSP 2023 satellite workshop (IEEE Xplore, ICASSPW): programme with titles and authors.
prog = urljoin(hist, "2023/programDetails.html")
name = "8th International Workshop on Sign Language Translation and Avatar Technology (SLTAT 2023), ICASSP 2023 satellite"
cover.name, n = name, 0
for title, auth in re.findall(r"<li>(?:<strong>[^<]*</strong>)?([^<]*)<br>\s*<em>(.*?)</em>", get(prog), re.S):
    doi = crossref(clean(title), "ICASSPW")
    n += bool(doi)
    add("SLTAT", 2023, "workshop", clean(title), name, url=f"https://doi.org/{doi}" if doi else prog, doi=doi,
        authors=[re.sub(r"\(.*", "", a).strip() for a in re.split(r"(?:^|\s)-\s", clean(auth)) if a.strip()])
cover("SLTAT", 2023, "workshop", prog, f"{n} matched to IEEE ICASSPW 2023 via Crossref; no abstracts or PDFs on the site")
# 2025, at ACM IVA 2025 (IVA Adjunct proceedings): session table with ACM DOIs.
url = "https://sltat2025.github.io/SLTAT2025-SessionsDetail.html"
name = "9th Workshop on Sign Language Translation and Avatar Technologies (SLTAT 2025), at ACM IVA 2025"
cover.name = name
for doi, title, auth in re.findall(r'<td align="right">\d+</td>\s*<td><a href="https://doi.org/([^"]+)"[^>]*>(.*?)</a></td>\s*<td>(.*?)</td>', get(url), re.S):
    add("SLTAT", 2025, "workshop", clean(title), name, url="https://doi.org/" + doi, doi=doi, authors=people(auth))
cover("SLTAT", 2025, "workshop", url, "titles, authors and ACM DOIs from the session table; dl.acm.org not fetched, so no abstracts")
# 2017, a session at HCI International: titles from the history page; author lists mix in affiliations, so left empty.
url = urljoin(hist, "sltat_2017.htm")
name = "SLTAT 2017 (session at HCI International 2017)"
cover.name = name
for li in re.findall(r"<li>\s*<em>(.*?)</em>", get(url), re.S):
    pdf = re.search(r'href="([^"]+)"', li)
    add("SLTAT", 2017, "workshop-nonarchival", clean(li), name, url=url, pdf_url=urljoin(url, pdf[1]) if pdf else "")
cover("SLTAT", 2017, "workshop-nonarchival", url, "presentation list; authors not split from affiliations on the page, left empty")
def names(s):
    return [a.strip() for a in re.split(r",\s*|\s+and\s+", clean(s)) if a.strip()]


# Jan 2011, Berlin: only the home page was ever archived; its programme page (abstracts, slides) has no capture.
url = "https://web.archive.org/web/20111019053512/http://embots.dfki.de/SLTAT11-Berlin/"
assert "10-11 Jan 2011" in get(url)
cover("SLTAT", 2011, "skip", url, "1st SLTAT, Berlin, Jan 2011: abstracts and slides were on program.html, which "
      "web.archive.org never captured (CDX for embots.dfki.de/SLTAT11-Berlin/* has only index, showreel, css, a photo)")
# Oct 2011, Dundee (with ASSETS 2011): accepted list on the archived site; papers, abstracts and PDFs on the live UEA site.
arch = "https://web.archive.org/web/20131119021614/http://embots.dfki.de:80/SLTAT/acceptedPapers.html"
listed = {title_key(t) for t in re.findall(r"<li/><h3>(.*?)</h3>", get(arch), re.S)}
url = "http://vhg.cmp.uea.ac.uk/demo/SLTAT2011Dundee/"
name = "Second International Workshop on Sign Language Translation and Avatar Technology (SLTAT 2011), Dundee, with ASSETS 2011"
cover.name = name
for title, auth, rest in re.findall(r"<b>(?:[\d:]+|Poster Session):&nbsp;</b>\s*</td>\s*<td[^>]*>(.*?)</td>.*?<b>Authors:&nbsp;</b>\s*</td>\s*<td[^>]*>(.*?)</td>(.*?)</table>", get(url), re.S):
    ab = re.search(r'href="(\d+\.html)"', rest)
    pdf = re.search(r'href="(\d+\.pdf)"', rest)
    abstract = re.search(r"<h3>Summary</h3>\s*<blockquote>(.*?)</blockquote>", get(urljoin(url, ab[1])), re.S) if ab else None
    add("SLTAT", 2011, "workshop", clean(title), name, url=urljoin(url, ab[1]) if ab else url, abstract=abstract[1] if abstract else "",
        pdf_url=urljoin(url, pdf[1]) if pdf else "", authors=names(re.sub(r"\(<a href=\"mailto.*?</a>\)", "", auth)))
got = {title_key(r["title"]) for r in records if r["venue_name"] == name}
cover("SLTAT", 2011, "workshop", url, f"live accepted-papers page of the official proceedings host; archived list {arch} "
      f"has {len(listed)} titles, {len(listed & got)} of them found here")
# 2013, Chicago: programme of oral and poster presentations with slides; no papers. The invited talk is not a list item.
url = urljoin(hist, "program.html")
name = "Third International Symposium on Sign Language Translation and Avatar Technology (SLTAT 2013), Chicago"
cover.name = name
for title, auth in re.findall(r'<li><a href="slides/[^"]+">(.*?)</a><br>.*?<em>(.*?)</em></li>', get(url), re.S):
    add("SLTAT", 2013, "workshop-nonarchival", clean(title), name, url=url, authors=names(clean(auth).lstrip("- ")))
cover("SLTAT", 2013, "workshop-nonarchival", url, "presentations only (orals and posters); slide PDFs not used as pdf_url")
# 2015, Paris: systems listed on page 2 of the programme booklet (a PDF, the rest of which holds one extended abstract
# per system). The official link on sltat2015.sciencesconf.org is dead, so the web.archive.org capture is used.
url = "https://web.archive.org/web/20240517220246id_/https://perso.limsi.fr/filhol/misc/SLTAT2015-programme.pdf"
assert "SLTAT2015-programme.pdf" in get("https://sltat2015.sciencesconf.org/")
name = "4th Workshop on Sign Language Translation and Avatar Technology (SLTAT 2015), Paris"
cover.name = name
page = pdf_text(get(url, binary=True), 2)[1]
for item in re.split(r"\n\d+\n", page.split("Lists of systems presented")[1])[1:]:
    lines = [x.strip() for x in item.strip().split("\n") if x.strip(" ‐-")]
    add("SLTAT", 2015, "workshop", " ".join(lines[:-1]), name, url=url, authors=names(lines[-1]))
cover("SLTAT", 2015, "workshop", url, "system presentations, each with an extended abstract in the booklet (not split out, "
      "so abstract and pdf_url are empty); title of the Greek GSL system loses a dash from the PDF text")
# 2019, Hamburg (after TISLR): schedule on the archived DGS-Korpus page; presentations and posters, no papers.
url = "https://web.archive.org/web/20210624220015/https://www.sign-lang.uni-hamburg.de/dgs-korpus/index.php/SLTAT.html"
name = "6th Workshop on Sign Language Translation and Avatar Technology (SLTAT 2019), Hamburg"
cover.name = name
for title, auth in re.findall(r'<td valign="top">([^<]+?)\s*\(<em>(.*?)</em>\)</td>', get(url)):
    add("SLTAT", 2019, "workshop-nonarchival", clean(title), name, url=url, authors=names(auth))
cover("SLTAT", 2019, "workshop-nonarchival", url, "presentations and posters from the schedule; the live page is gone (404)")
cover("SLTAT", 2022, "skip", hist, "at LREC 2022; in the ACL Anthology (2022.sltat-1), covered there")

# General workshops with some sign language papers: not wholly on sign language, so not taken all-volume.
for y in (2017, 2019, 2021, 2023, 2025):
    cover("ICCV", y, "skip", f"https://openaccess.thecvf.com/ICCV{y}_workshops/menu",
          "Assistive Computer Vision and Robotics (ACVR): general assistive workshop, not substantially on sign language; "
          "its CVF volume is keyword-screened by cvf.py")

save("other_workshops", records, coverage)
