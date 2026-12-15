"""AAAI (with IAAI, EAAI, student abstracts, demos) and IJCAI. AAAI 2010+ from ojs.aaai.org issues; AAAI/IAAI before
2010 from the aaai.org digital library (its WordPress REST listing of papers); IJCAI from ijcai.org/proceedings.
Listings have no abstracts: title match, then the paper page of each candidate."""
import json, re, urllib.error
from common import clean, get, matches, record, save, title_key

records, coverage = [], []


def track_of(section):
    s = section.lower()
    return "student" if re.search(r"student|undergraduate|doctoral", s) else "demo" if "demo" in s else \
        "journal" if "journal track" in s else "main"


def meta_page(url, abstract_rx):
    h = get(url)
    meta = lambda k: [clean(v) for v in re.findall(rf'<meta name="{k}"[^>]*? content="([^"]*)"', h)]
    ab = re.search(abstract_rx, h, re.S) if abstract_rx else None
    return dict(abstract=ab[1] if ab else (meta("DC.Description") or [""])[0],
                authors=[" ".join(reversed(a.split(", ", 1))) for a in meta("citation_author")],
                pdf_url=(meta("citation_pdf_url") or [""])[0], doi=(meta("citation_doi") or [""])[0])


# ---------------- AAAI on OJS (2010+) ----------------
OJS = "https://ojs.aaai.org/index.php/AAAI/issue/archive"
issues, p = [], 1
while True:
    try:
        h = get(OJS if p == 1 else f"{OJS}/{p}")
    except urllib.error.HTTPError as e:  # past the last archive page
        if e.code != 404:
            raise
        break
    found = re.findall(r'<a class="title" href="([^"]+/issue/view/\d+)">\s*(.*?)\s*</a>\s*(?:<div class="series">\s*(.*?)\s*</div>)?', h, re.S)
    if not found:
        break
    issues += found
    p += 1
for url, ititle, series in issues:
    vol = int(re.search(r"Vol\. (\d+)", series)[1])
    year = vol + 1986  # AAAI volume 24 is AAAI-10, volume 40 is AAAI-26
    h = get(url)
    secs = re.split(r'<div class="section">', h)
    n, hits, per = 0, 0, {}
    for sec in secs[1:] if len(secs) > 1 else secs:
        head = clean((re.search(r"<h2>(.*?)</h2>", sec, re.S) or [None, ""])[1])
        arts = re.findall(r'<h3 class="title">\s*<a id="article-\d+" href="([^"]+)">(.*?)</a>', sec, re.S)
        n += len(arts)
        per[head or "-"] = len(arts)
        for u, t in arts:
            if matches(clean(t)):
                f = meta_page(u, None)
                tr = track_of(head + " " + (ititle if "Technical Track" not in ititle else ""))
                records.append(record(source="aaai_ojs", title=t, year=year, venue="AAAI", track=tr, url=u,
                                      venue_name=f"{clean(ititle)} ({series}): {head}".strip(": "), **f))
                hits += 1
    total = h.count('class="obj_article_summary"')
    assert n == total, f"{url}: parsed {n} of {total}"
    note = "title match; " + "; ".join(f"{k}: {v}" for k, v in per.items())
    coverage.append(dict(venue="AAAI", year=year, track=track_of(ititle), listed=n, matched=hits, url=url,
                         note=f"{clean(ititle)} ({series}) | {note[:600]}" + ("" if n >= 20 else " | few papers, check")))

# ---------------- AAAI / IAAI before 2010: aaai.org digital library ----------------
WP = "https://aaai.org/wp-json/wp/v2/papers?per_page=100&_fields=id,link,title,class_list&page="
old, seen, p = {}, set(), 1
while True:
    try:
        page = json.loads(get(WP + str(p)))
    except urllib.error.HTTPError as e:  # 400 past the last page
        if e.code != 400:
            raise
        break
    for x in page:
        procs = [c[len("proceeding-"):] for c in x["class_list"] if c.startswith("proceeding-")]
        # conference-level slugs: aaai-23-2008, iaai-21-2009, iaai89 ... iaai08
        conf = next((s for s in procs if re.fullmatch(r"(?:aaai|iaai)-\d+-\d{4}|iaai\d\d", s)), None)
        if conf:
            y = int(conf[-4:]) if "-" in conf else (1900 if int(conf[-2:]) > 50 else 2000) + int(conf[-2:])
            key = (y, title_key(x["title"]["rendered"]))
            if y < 2010 and key not in seen:  # 2010+ comes from OJS; the same paper can sit under two slugs (iaai01, iaai-13-2001)
                seen.add(key)
                old.setdefault((conf, y), []).append((x["link"], clean(x["title"]["rendered"]), procs))
    if len(page) < 100:
        break
    p += 1
for (conf, y), items in sorted(old.items(), key=lambda kv: kv[0][1]):
    hits = 0
    for u, t, procs in items:
        if matches(t):
            h = get(u)
            part = lambda c: (re.search(rf'<div class="{c}">(.*?)</div>', h, re.S) or [None, ""])[1]
            au = re.search(r'<div class="author-output">(.*?)</div>', h, re.S)
            pdf = re.search(r'<div class="pdf-button">\s*<a href="([^"]+)"', h)
            doi = re.search(r"10\.\d{4,}/[^\s<\"]+", part("doi-output"))
            records.append(record(source="aaai_library", title=t, year=y, venue="AAAI", track="main", url=u,
                                  venue_name=f"{conf.upper()} ({', '.join(procs)}) {clean(part('attribute-output'))}".strip(),
                                  abstract=part("abstract-output"), pdf_url=pdf[1] if pdf else "", doi=doi[0] if doi else "",
                                  authors=re.findall(r"<p[^>]*>(.*?)</p>", au[1], re.S) if au else []))
            hits += 1
    coverage.append(dict(venue="AAAI", year=y, track="main", listed=len(items), matched=hits, url=f"https://aaai.org/proceeding/{conf}/",
                         note=f"aaai.org digital library {conf} (via its WordPress REST listing); title match"
                              + ("" if len(items) >= 20 else "; few papers, check")))

coverage.append(dict(venue="AAAI", year=None, track="main", listed=None, matched=None, url="https://aaai.org/aaai-publications/aaai-conference-proceedings/",
                     note="no AAAI conference in 1981, 1985, 1989, 1995, 2001, 2003, 2009 (IJCAI years); IAAI 2007 is inside AAAI-07, "
                          "IAAI 2009 (iaai-21-2009) has no papers in the library listing"))

# ---------------- IJCAI ----------------
IJ = "https://www.ijcai.org"
seen_ij = set()
vols = sorted(set(re.findall(r'href="/proceedings/(\d{4}(?:-\d)?)/?"', get(IJ + "/past_proceedings"))))
for v in vols:
    url = f"{IJ}/proceedings/{v}/"
    h = get(url)
    n, hits, per, total = 0, 0, {}, 0
    for sec in re.split(r'<div class="section" id="section\d+">', h)[1:]:
        head = clean((re.search(r'<div class="section_title"><h3>(.*?)</h3>', sec, re.S) or [None, ""])[1])
        papers = re.findall(r'<a class="title" href="([^"]+)">(.*?)</a>', sec, re.S)
        total += len(papers)
        papers = [(u, t) for u, t in papers if u not in seen_ij]  # 1977-2001: the -1 and -2 pages list the same papers
        seen_ij.update(u for u, _ in papers)
        n += len(papers)
        per[head] = per.get(head, 0) + len(papers)
        for u, t in papers:
            if matches(clean(t)):
                f = meta_page(IJ + u if u.startswith("/") else u, r'<div class="article__abstract">\s*<p class="eyebrow">Abstract</p>\s*(.*?)</div>')
                records.append(record(source="ijcai", title=t, year=int(v[:4]), venue="IJCAI", track=track_of(head), url=IJ + u,
                                      venue_name=f"IJCAI {v}: {head}", **f))
                hits += 1
    assert total == h.count('class="paper_wrapper'), f"{url}: parsed {total} of {h.count('class=' + chr(34) + 'paper_wrapper')}"
    coverage.append(dict(venue="IJCAI", year=int(v[:4]), track="main", listed=n, matched=hits, url=url,
                         note=f"IJCAI {v}; title match; " + (f"{total - n} papers already listed on the other volume page, counted once; " if total > n else "") + "sections: " + "; ".join(f"{k}: {c}" for k, c in per.items())[:600]
                              + ("" if n >= 20 else " | few papers, check")))
save("aaai_ijcai", records, coverage)
