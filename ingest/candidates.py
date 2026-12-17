"""Step 0 of the ingest: which papers in data/papers.json go on to screening, and why the others don't.
Writes ingest/candidates.json (to screen) and ingest/excluded.tsv (id, title, reason). Run after link.py.

    python3 ingest/candidates.py PLATFORM_PAPERS_EXPORT.json

The export is the review platform's papers (list, or {"papers": [...]}); papers already there are skipped.
A paper is screened only if it has a Semantic Scholar id (the platform's paper_id) and a public PDF that downloads
as a PDF (fetched here into cache/pdfs/<s2 id>.pdf)."""
import csv, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "discovery"))
from common import CACHE, ROOT, cache_file, get, title_key

PDFS = CACHE / "pdfs"
OUT = ROOT / "ingest"


def fetch_pdf(p):
    """cache/pdfs/<id>.pdf, or the reason there is none."""
    f = PDFS / (p["semantic_scholar"]["id"] + ".pdf")
    if f.exists():
        return f, ""
    try:
        raw = get(p["pdf_url"], binary=True, tries=3)
    except Exception as e:  # any failure means: no public PDF
        return None, f"PDF not reachable ({type(e).__name__}: {str(e)[:80]})"
    if not raw.startswith(b"%PDF-"):
        return None, "PDF URL does not return a PDF"
    PDFS.mkdir(parents=True, exist_ok=True)
    f.write_bytes(raw)
    cache_file(p["pdf_url"]).unlink(missing_ok=True)  # get() keeps a copy too; one is enough
    return f, ""


def main():
    platform = json.load(open(sys.argv[1]))
    platform = platform.get("papers", platform) if isinstance(platform, dict) else platform
    on_platform = {x["paper_id"] for x in platform} | {title_key(x["title"]) for x in platform}
    keep, excluded = [], []
    for p in json.load(open(ROOT / "data/papers.json")):
        s2 = (p.get("semantic_scholar") or {}).get("id")
        reason = ("Not published between 2017 and 2026" if not 2017 <= p["year"] <= 2026
                  else "No public PDF URL" if not p["pdf_url"]
                  else "No Semantic Scholar ID" if not s2
                  else "Already on the review platform" if s2 in on_platform or title_key(p["title"]) in on_platform
                  else "")
        if not reason:
            f, reason = fetch_pdf(p)
            if f:
                keep.append(dict(p, paper_id=s2, pdf_file=str(f.relative_to(ROOT))))
        if reason:
            excluded.append((p["id"], p["title"], reason))
    (OUT / "candidates.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False) + "\n")
    with open(OUT / "excluded.tsv", "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["id", "title", "reason"])
        w.writerows(excluded)
    print(len(keep), "candidates;", len(excluded), "excluded")


if __name__ == "__main__":
    main()
