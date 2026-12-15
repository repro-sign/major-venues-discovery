"""Semantic Scholar bulk search: title AND abstract, all venues. Finds papers whose title gives no clue.
Keyless access is heavily rate limited; get() retries, and finished pages are cached."""
import json, urllib.parse
from common import get, save, record
from venues import label_s2

# Semantic Scholar matches word stems, so "signed languages" etc. return the same set as "sign language".
# "deaf" alone (about 109,000 hits, mostly audiology) is left out: a deaf-related paper is only in scope when it
# involves sign language, and then it says so.
QUERIES = ['"sign language"', 'fingerspelling', '"finger spelling"', '"signing avatar"', '"sign recognition" + gloss', '"gloss-free"',
           '"sign spotting"', '"continuous sign"', '"isolated sign"', 'SignWriting', 'HamNoSys', 'WLASL', '"PHOENIX-2014T"', 'How2Sign',
           '"CSL-Daily"']
FIELDS = "title,abstract,venue,publicationVenue,year,externalIds,openAccessPdf,url,authors,journal"
seen, queries = {}, []
for q in QUERIES:
    token, total, n = "", None, 0
    while token is not None:
        u = "https://api.semanticscholar.org/graph/v1/paper/search/bulk?" + urllib.parse.urlencode({"query": q, "fields": FIELDS, **({"token": token} if token else {})})
        d = json.loads(get(u, delay=3, tries=40))
        total = d["total"] if total is None else total
        for p in d["data"] or []:
            n += 1
            seen[p["paperId"]] = p
        token = d.get("token")
    queries.append(dict(venue="Semantic Scholar", year=None, track=q, listed=n, matched=0, url="https://api.semanticscholar.org/", note=f"search reported {total} results"))
    print(q, total, n, flush=True)

records = []
for p in seen.values():
    x = p.get("externalIds") or {}
    v = label_s2(p.get("venue") or "", x.get("DBLP", ""))
    if not v or not p.get("year"):
        continue
    records.append(record(source="semantic_scholar", title=p["title"], abstract=p.get("abstract") or "", year=p["year"], venue=v[0], track=v[1],
                          venue_name=p["venue"], url=p["url"], doi="" if x.get("DOI", "").lower().startswith("10.48550/") else x.get("DOI", ""), arxiv_id=x.get("ArXiv", ""), authors=[a["name"] for a in p["authors"] or []],
                          pdf_url=(p.get("openAccessPdf") or {}).get("url") or "", ids={"s2": p["paperId"], "dblp": x.get("DBLP", ""), "acl": x.get("ACL", "")}))
save("semantic_scholar", [r for r in records if r["matched"]], queries)
