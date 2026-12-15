"""Title search over the complete DBLP dump (1.1 GB), which covers venues and years that have no open proceedings site.
Also counts sign language titles in every other venue, to show what the venue list leaves out (data/out_of_scope_venues.json)."""
import collections, gzip, html, json, re, subprocess
from common import CACHE, ROOT, STRONG, clean, record, save
from venues import label

DUMP = CACHE / "dblp.xml.gz"
if not DUMP.exists():
    CACHE.mkdir(exist_ok=True)
    tmp = DUMP.with_suffix(".part")
    subprocess.run(["curl", "-sf", "-C", "-", "--retry", "10", "-o", tmp, "https://dblp.org/xml/dblp.xml.gz"], check=True)
    tmp.rename(DUMP)

START = re.compile(r'<(article|inproceedings)\b[^>]*\bkey="([^"]+)"')
field = lambda s, t: [clean(html.unescape(x)) for x in re.findall(rf"<{t}\b[^>]*>(.*?)</{t}>", s, re.S)]
records, other, examples = [], collections.Counter(), collections.defaultdict(list)
listed, matched = collections.Counter(), collections.Counter()


def handle(key, s):
    title = (field(s, "title") or [""])[0].rstrip(".")
    venue = (field(s, "booktitle") + field(s, "journal") + [""])[0]
    year = (field(s, "year") or ["0"])[0]
    v = label(venue, key)
    if not v:
        if STRONG.search(title) and not key.startswith("journals/corr/"):
            other[key.rsplit("/", 1)[0]] += 1
            examples[key.rsplit("/", 1)[0]].append((venue, int(year)))
        return
    k = (v[0], int(year), v[1])
    listed[k] += 1
    links = field(s, "ee")
    doi = next((l.split("doi.org/", 1)[1] for l in links if "doi.org/" in l), "")
    r = record(source="dblp", title=title, year=year, venue=v[0], track=v[1], venue_name=venue, doi=doi, authors=[re.sub(r" \d{4}$", "", a) for a in field(s, "author")],
               url=links[0] if links else f"https://dblp.org/rec/{key}", ids={"dblp": key})
    if r["matched"]:
        matched[k] += 1
        records.append(r)


# A closing tag and the next opening tag share a line in the dump, so split on openings, not on lines.
key, buf = None, []
with gzip.open(DUMP, "rt", encoding="iso-8859-1") as f:
    for line in f:
        m = START.search(line)
        if m:
            if key:
                handle(key, "".join(buf) + line[:m.start()])
            key, buf = m.group(2), [line[m.end():]]
        elif key:
            buf.append(line)
            if "</article>" in line or "</inproceedings>" in line:
                handle(key, "".join(buf))
                key, buf = None, []
assert sum(listed.values()) > 150_000, "dump looks truncated"
save("dblp", records, [dict(venue=k[0], year=k[1], track=k[2], listed=n, matched=matched[k], url="https://dblp.org/xml/", note="") for k, n in sorted(listed.items())])
top = [dict(dblp=k, papers=n, name=collections.Counter(e[0] for e in examples[k]).most_common(1)[0][0], years=f"{min(e[1] for e in examples[k])}-{max(e[1] for e in examples[k])}") for k, n in other.most_common(60)]
(ROOT / "data/out_of_scope_venues.json").write_text(json.dumps(top, indent=1, ensure_ascii=False) + "\n")
