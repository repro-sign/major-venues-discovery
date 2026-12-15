"""Adds Semantic Scholar links and PDF links to data/candidates.json, then writes data/papers.json (the included papers).
Lookup order: Semantic Scholar id already known, then DOI / arXiv / ACL id in one batch call, then exact title match."""
import difflib, json, os, re, sys, time, urllib.error, urllib.parse
from common import CACHE, ROOT, cache_file, get, title_key

API = "https://api.semanticscholar.org/graph/v1/paper/"
FIELDS = "paperId,url,title,year,externalIds,openAccessPdf"
# Keyless access shares a small rate limit with everyone; with a free key it is about 1 request a second.
# The key: env SEMANTIC_SCHOLAR_KEY, or a line SEMANTIC_SCHOLAR_KEY="..." in .env (gitignored).
ENV = ROOT / ".env"
if "SEMANTIC_SCHOLAR_KEY" not in os.environ and ENV.exists():
    os.environ.update(re.findall(r'^\s*(SEMANTIC_SCHOLAR_KEY)\s*=\s*["\']?([^"\'\s]+)', ENV.read_text(), re.M))
KEY = {"x-api-key": os.environ["SEMANTIC_SCHOLAR_KEY"]} if os.environ.get("SEMANTIC_SCHOLAR_KEY") else {}
# --ids-only skips the slow one-request-per-paper title lookups; papers found that way are added on a later full run.
IDS_ONLY = "--ids-only" in sys.argv


def same_title(a, b):
    a, b = title_key(a), title_key(b)
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.92


def batch(ids):
    out = {}
    for i in range(0, len(ids), 400):
        chunk = ids[i:i + 400]
        res = json.loads(get(API + "batch?fields=" + FIELDS, data={"ids": chunk}, headers=KEY, delay=1 if KEY else 3, tries=40))
        out.update({k: v for k, v in zip(chunk, res) if v})
    return out


def by_title(title):
    url = API + "search/match?" + urllib.parse.urlencode({"query": title, "fields": FIELDS})
    delay = 1 if KEY else 3
    try:
        d = json.loads(get(url, headers=KEY, delay=delay, tries=40))
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        # 404 = no match. get() caches only answers, so record it here, and keep the pause get() skips on errors
        # (without it the next request comes at once and draws a 429 and a long backoff).
        CACHE.mkdir(exist_ok=True)
        cache_file(url).write_text('{"data": []}')
        time.sleep(delay)
        return None
    hit = (d.get("data") or [None])[0]
    return hit if hit and same_title(hit["title"], title) else None


def main():
    f = ROOT / "data/candidates.json"
    papers = json.load(open(f))
    todo = [p for p in papers if p["screening"]["decision"] != "exclude" and p["in_scope"]]
    wanted = {}
    for p in todo:
        p["semantic_scholar"] = None
        if p["ids"].get("s2"):
            wanted[p["id"]] = [p["ids"]["s2"]]
        else:
            wanted[p["id"]] = ([f"DOI:{p['doi']}"] if p["doi"] else []) + ([f"ARXIV:{p['arxiv_id']}"] if p["arxiv_id"] else []) + \
                              ([f"ACL:{p['ids']['acl']}"] if p["ids"].get("acl") else [])
    found = batch(sorted({i for v in wanted.values() for i in v}))
    for n, p in enumerate(todo):
        hit = next((found[i] for i in wanted[p["id"]] if i in found and same_title(found[i]["title"], p["title"])), None) \
            or (None if IDS_ONLY else by_title(p["title"]))
        if hit:
            x = hit.get("externalIds") or {}
            p["semantic_scholar"] = dict(id=hit["paperId"], url=hit["url"], open_access_pdf=(hit.get("openAccessPdf") or {}).get("url") or "")
            p["arxiv_id"] = p["arxiv_id"] or x.get("ArXiv", "")
            doi = (x.get("DOI") or "").lower()
            p["doi"] = p["doi"] or ("" if doi.startswith("10.48550/") else doi)  # an arXiv DOI names the preprint
        if not p["pdf_url"]:
            p["pdf_url"] = f"https://arxiv.org/pdf/{p['arxiv_id']}" if p["arxiv_id"] else (p["semantic_scholar"] or {}).get("open_access_pdf", "")
        if n % 200 == 0:
            print(n, "of", len(todo), file=sys.stderr, flush=True)
    f.write_text(json.dumps(papers, indent=1, ensure_ascii=False) + "\n")
    keep = [p for p in papers if p["screening"]["decision"] == "include" and p["in_scope"]]
    (ROOT / "data/papers.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False) + "\n")
    print(len(keep), "papers;", sum(bool(p["semantic_scholar"]) for p in keep), "with Semantic Scholar;",
          sum(bool(p["pdf_url"]) for p in keep), "with a PDF link")


if __name__ == "__main__":
    main()
