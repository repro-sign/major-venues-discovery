"""Merges data/raw/*.jsonl into one record per paper, applies screening decisions and writes data/candidates.json.
Run after the harvesters; then link.py adds Semantic Scholar and PDF links."""
import collections, csv, json, re
from common import ROOT, RAW, matches, title_key
from venues import IN_SCOPE

# Official proceedings first, then indexes. The first source of a paper supplies its title, venue and abstract.
# Any harvester not named here ranks with the official ones, ahead of the two indexes.
# The workshop-series harvesters come first so that every edition of SLRTP or SLTAT carries that venue label,
# whichever conference hosted it (the host stays in venue_name).
PRIORITY = ["acl_anthology", "slrtp", "signlang_lrec", "other_workshops", "cvf", "ecva", "bmvc", "dblp", "semantic_scholar"]
rank = lambda source: PRIORITY.index(source) if source in PRIORITY else PRIORITY.index("dblp") - 0.5
# A title naming sign language outright is in scope without reading further.
OBVIOUS = re.compile(r"(?<![a-z])(?:sign(?:ed)?[- ]languages?|fingerspell|finger[- ]spell|signwriting|hamnosys|langues? des signes"
                     r"|lengua de (?:signos|señas)|língua (?:brasileira )?de sinais|sign language)", re.I)


# Sign language workshop series, named the same across editions whichever proceedings published them.
SERIES = {"SLTAT": r"sign language translation and avatar|\bSLTAT\b",
          "Sign-Lang@LREC": r"representation and processing of sign languages|sign-lang@lrec",
          "SLRTP": r"\bSLRTP\b|sign language recognition, translation,? (?:and|&) production",
          "AT4SSL": r"translation for sign(?:ed)? and spoken languages|\bAT4SSL\b",
          "WSLP": r"workshop on sign language processing",
          "MSLR": r"multimodal sign language recognition"}


def load():
    out = []
    for f in sorted(RAW.glob("*.jsonl")):
        for line in open(f):
            r = json.loads(line)
            r["matched"] = matches(r["title"], r["abstract"])  # current pattern, not the one at harvest time
            if r["matched"] or r["all_volume"]:
                out.append(r)
    # A url that several papers of one source share is a listing page, not the paper's own address.
    n = collections.Counter((r["source"], r["url"]) for r in out)
    for r in out:
        r["shared_url"] = n[r["source"], r["url"]] > 1
    return out


def keys(r):
    """Identifiers under which two records are the same paper."""
    # An arXiv DOI (10.48550/arxiv.*) names the preprint, not the published paper.
    k = [("doi", r["doi"])] if r["doi"] and not r["doi"].startswith("10.48550/") else []
    k += [("arxiv", r["arxiv_id"])] if r["arxiv_id"] else []
    # A journals/corr DBLP key is the arXiv preprint's entry, not the published paper's.
    k += [(n, v) for n, v in r["ids"].items() if v and n in ("acl", "dblp", "s2") and not v.startswith("journals/corr/")]
    k += [("url", re.sub(r"^https?://(www\.)?|/$", "", r["url"]))] if r["url"] and not r["shared_url"] else []
    t = title_key(r["title"])
    if len(t) > 15:  # short titles ("Introduction") repeat across volumes
        k += [("title", t, r["venue"], r["year"] + d) for d in (-1, 0, 1)]
    return k


def group(records):
    parent = list(range(len(records)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    # Hard identifiers of each group: two groups that disagree on one are different papers, whatever their titles.
    # (Not the Semantic Scholar id: Semantic Scholar has duplicate entries for some papers.)
    # Nor a DOI from Semantic Scholar, which is sometimes wrong (TPAMI 2007: 10.1109/tpami.2007.15 for .250597).
    hard = [{k[0]: k[1] for k in keys(r) if k[0] in ("acl", "dblp", "arxiv") or k[0] == "doi" and r["source"] != "semantic_scholar"}
            for r in records]
    first = {}
    for i, r in enumerate(records):
        for k in keys(r):
            a, b = find(i), find(first.setdefault(k, i))
            if a != b and all(hard[a].get(n, v) == v for n, v in hard[b].items()):
                parent[a] = b
                hard[b].update(hard[a])
    groups = collections.defaultdict(list)
    for i, r in enumerate(records):
        groups[find(i)].append(r)
    return list(groups.values())


def combine(rs):
    rs = sorted(rs, key=lambda r: rank(r["source"]))
    top = rs[0]
    pick = lambda f: next((r[f] for r in rs if r[f]), "")
    ids = {}
    for r in reversed(rs):
        ids.update({k: v for k, v in r["ids"].items() if v and k in ("acl", "dblp", "s2")})  # harvesters also keep notes there
    # Venue, year and track come from the most official source, so an index cannot relabel a workshop paper as main.
    p = dict(title=top["title"], authors=next((r["authors"] for r in rs if r["authors"]), []), year=top["year"], venue=top["venue"],
             track=top["track"], venue_name=top["venue_name"] or pick("venue_name"), url=top["url"], pdf_url=pick("pdf_url"),
             doi=pick("doi"), arxiv_id=pick("arxiv_id"), openreview_id=pick("openreview_id"), abstract=pick("abstract"),
             all_volume=any(r["all_volume"] for r in rs), ids=ids, sources=sorted({r["source"] for r in rs}, key=rank))
    p["matched"] = matches(p["title"], p["abstract"])
    p["series"] = next((n for n, rx in SERIES.items() if re.search(rx, p["venue"] + " " + p["venue_name"], re.I)), "")
    # SLRTP is a workshop at ECCV/CVPR/ICCV, so it counts whichever harvester found it.
    p["in_acl_anthology"] = "acl" in ids
    # Everything in the ACL Anthology is in scope; SLRTP is a workshop at ECCV/CVPR/ICCV, whichever harvester found it.
    p["in_scope"] = p["in_acl_anthology"] or p["venue"] in IN_SCOPE or any("SLRTP" in r["venue_name"] or r["source"] == "slrtp" for r in rs)
    p["id"] = ("acl:" + ids["acl"] if "acl" in ids else "doi:" + p["doi"] if p["doi"] else "dblp:" + ids["dblp"] if "dblp" in ids
               else "arxiv:" + p["arxiv_id"] if p["arxiv_id"] else "s2:" + ids["s2"] if "s2" in ids
               else f"title:{p['venue']}:{p['year']}:{title_key(p['title'])[:80]}")
    return p


def screening():
    """data/screening/*.tsv: id, title, decision (include/exclude), reason. Files are read in name order; later rows win.
    Also keyed by title, because a paper's id changes when a later source adds its DOI."""
    out = {}
    for f in sorted((ROOT / "data/screening").glob("*.tsv")):
        for row in csv.DictReader(open(f), delimiter="\t"):
            assert row["decision"] in ("include", "exclude"), (f.name, row)
            out[row["id"]] = row
            if row.get("title"):
                out["title:" + title_key(row["title"])] = row
    return out


def main():
    records = load()
    papers = [combine(g) for g in group(records)]
    ids = collections.Counter(p["id"] for p in papers)
    assert max(ids.values()) == 1, [i for i, n in ids.items() if n > 1][:10]
    decisions = screening()
    for p in papers:
        d = decisions.get(p["id"]) or decisions.get("title:" + title_key(p["title"]))
        if d:
            p["screening"] = dict(decision=d["decision"], reason=d["reason"])
        elif p["all_volume"]:
            p["screening"] = dict(decision="include", reason="volume devoted to sign language")
        elif OBVIOUS.search(p["title"]):
            p["screening"] = dict(decision="include", reason="title names sign language")
        else:
            p["screening"] = dict(decision="unscreened", reason="")
    papers.sort(key=lambda p: (-p["year"], p["venue"], p["title"].lower()))
    # Every harvester's per-volume rows in one file: what was scanned, how many papers each volume listed, what is missing.
    coverage = [dict(source=f.name.split(".")[0], **row) for f in sorted(RAW.glob("*.coverage.json")) for row in json.load(open(f))]
    (ROOT / "data/coverage.json").write_text(json.dumps(coverage, indent=1, ensure_ascii=False) + "\n")
    (ROOT / "data/candidates.json").write_text(json.dumps(papers, indent=1, ensure_ascii=False) + "\n")
    c = collections.Counter(p["screening"]["decision"] for p in papers)
    print(len(papers), "papers from", len(records), "records;", dict(c))


if __name__ == "__main__":
    main()
