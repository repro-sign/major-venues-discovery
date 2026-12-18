"""Turns the per-paper annotations (ingest/annotations/<paper_id>.json) into files the review platform's backend
imports with seed.py, and checks them. Run after the annotation agents.

    python3 ingest/build.py DATASETS_EXPORT.json METRICS_EXPORT.json [UI_REPO/js/datasets/iso639-3.js]

The exports are the platform's current catalogues; new dataset and metric records are created only for names not
already there. With the UI's language list, every language code of a new dataset is checked against it. Writes:
  ingest/screening.tsv          every annotated paper: decision, reason, evidence (excluded papers stay here only)
  ingest/import/datasets.json   new datasets   } seed.py --collection datasets / metrics / papers --data <file>,
  ingest/import/metrics.json    new metrics    } in this order, so the papers' relations resolve
  ingest/import/papers.json     included papers, all review fields pre-filled, status needs_review
Unnamed datasets are named unnamed-needs-pocketbase-id-<n>: the import must replace each with a fresh unnamed-<id>.
Problems that need a human are printed and listed in ingest/checks.tsv."""
import csv, json, re, subprocess, sys, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "discovery"))
from common import CACHE, ROOT

HERE = ROOT / "ingest"
ANN = HERE / "annotations"
PLACEHOLDER = "unnamed-needs-pocketbase-id"

AREAS = {"Translation", "Recognition", "Segmentation / tokenization", "Alignment", "Signing detection",
         "Generation / production", "Unsupervised / representation learning", "Spotting / glossing", "Transcription",
         "Language identification", "Retrieval", "Avatar systems"}
SUB_AREAS = {"Isolated fingerspelling images", "Isolated fingerspelling videos", "Continuous fingerspelling videos",
             "Isolated signing videos", "Continuous signing videos", "Gloss-to-text", "Text-to-gloss", "Video-to-text",
             "Text-to-video", "Pose-to-text", "Text-to-pose"}
REASONS = {"The paper is not in English", "Paper is not on Sign Language Processing",
           "Does not have quantitative experiments", "Requires specialized hardware"}
YES_NO = ("main_experiment_has_ranking", "copied_scores", "includes_human_evaluation", "potential_ethical_concerns")

# "Full name (ACRONYM)" for the venue labels outside the ACL Anthology; workshops get the host's "...Workshops (XW)".
FULL = {"CVPR": "IEEE/CVF Conference on Computer Vision and Pattern Recognition",
        "ICCV": "IEEE/CVF International Conference on Computer Vision", "ECCV": "European Conference on Computer Vision",
        "WACV": "IEEE/CVF Winter Conference on Applications of Computer Vision", "ACCV": "Asian Conference on Computer Vision",
        "BMVC": "British Machine Vision Conference", "FG": "IEEE International Conference on Automatic Face and Gesture Recognition",
        "NeurIPS": "Conference on Neural Information Processing Systems", "ICML": "International Conference on Machine Learning",
        "ICLR": "International Conference on Learning Representations",
        "AISTATS": "International Conference on Artificial Intelligence and Statistics", "COLM": "Conference on Language Modeling",
        "AAAI": "AAAI Conference on Artificial Intelligence", "IJCAI": "International Joint Conference on Artificial Intelligence",
        "ACM MM": "ACM International Conference on Multimedia",
        "TPAMI": "IEEE Transactions on Pattern Analysis and Machine Intelligence", "IJCV": "International Journal of Computer Vision",
        "TMLR": "Transactions on Machine Learning Research", "JMLR": "Journal of Machine Learning Research",
        "SLRTP": "Workshop on Sign Language Recognition, Translation and Production",
        "SLTAT": "International Workshop on Sign Language Translation and Avatar Technology",
        "Sign-Lang@LREC": "Workshop on the Representation and Processing of Sign Languages",
        "LREC-COLING": "Joint Intl. Conference on Computational Linguistics, Language Resources and Evaluation",
        "ACL-IJCNLP": "Annual Meeting of the ACL and Intl. Joint Conference on NLP",
        "AACL-IJCNLP": "Asia-Pacific Chapter of the ACL and Intl. Joint Conference on NLP",
        "IJCNLP-AACL": "Intl. Joint Conference on NLP and Asia-Pacific Chapter of the ACL"}
ACL_VENUES = {v["acronym"]: v["name"] for v in json.load(open(CACHE / "acl-anthology/data/json/venues.json")).values()}


def venue_name(p):
    v, track = p["venue"], p["track"]
    if track == "findings":
        return f"Findings of the Association for Computational Linguistics: {v} (Findings of {v})" if p["in_acl_anthology"] \
            else f"{FULL[v]} Findings ({v} Findings)"
    if track == "student" and p["in_acl_anthology"]:
        return f"{v} Student Research Workshop (SRW)"
    if track.startswith("workshop") and not p["in_acl_anthology"] and v not in ("SLRTP", "SLTAT", "Sign-Lang@LREC"):
        return f"{FULL[v]} Workshops ({v}W)"
    name = FULL.get(v) or ACL_VENUES.get(v)
    full = f"{name} ({v})" if name else v  # old Anthology workshops are labelled with their own title already
    assert len(full) <= 100, f"venue longer than the platform's 100 characters: {full}"
    return full


def norm(s):
    """Text for verbatim comparison: letters and digits only, lower case. Extraction differs from what a reader copies
    in hyphenation, dashes, quotes, ligatures and spacing, never in the words."""
    s = unicodedata.normalize("NFKC", s).lower()
    return "".join(c for c in s if c.isalnum())


def pdf_text(path):
    out = CACHE / "pdftext" / (Path(path).stem + ".txt")
    if not out.exists():
        out.parent.mkdir(exist_ok=True)
        out.write_text(subprocess.run(["swift", str(HERE / "pdftext.swift"), str(ROOT / path)], capture_output=True, text=True, check=True).stdout)
    return out.read_text()


def load_catalog(path, key):
    d = json.load(open(path))
    return {r["name"] for r in (d.get(key, d) if isinstance(d, dict) else d)}


def borderline():
    """ingest/borderline.tsv: paper_id, reason (completes "Borderline call because ...") for papers kept as borderline calls."""
    f = HERE / "borderline.tsv"
    return {r["paper_id"]: r["reason"].strip().rstrip(".") for r in csv.DictReader(open(f), delimiter="\t")} if f.exists() else {}


BORDERLINE = borderline()


def comment(pid, text):
    """Pre-filled comments say where they come from; borderline inclusions say why they were kept. Platform limit 1000."""
    parts = ([f"Borderline call because {BORDERLINE[pid]}."] if pid in BORDERLINE else []) + ([text.strip()] if text.strip() else [])
    return ("Discovery agent: " + " ".join(parts))[:1000] if parts else ""


def main():
    known_datasets, known_metrics = load_catalog(sys.argv[1], "datasets"), load_catalog(sys.argv[2], "metrics")
    iso = set(re.findall(r'\["([a-z]{3})",', open(sys.argv[3]).read())) if len(sys.argv) > 3 else None
    cands = {}
    for p in json.load(open(HERE / "candidates.json")):  # a paper listed twice (workshop + main version): keep the main one
        if p["paper_id"] not in cands or cands[p["paper_id"]]["track"] != "main":
            cands[p["paper_id"]] = p
    rows, checks, papers, new_datasets, new_metrics = [], [], [], {}, {}
    n_unnamed = 0
    refs = []
    for f in sorted(ANN.glob("*.json")):
        a = json.load(open(f))
        pid = a["paper_id"]
        assert f.stem == pid and pid in cands, f
        p = cands[pid]
        problem = lambda msg: checks.append((pid, p["title"], msg))
        assert a["decision"] in ("include", "exclude"), f
        rows.append((pid, p["title"], a["decision"], a.get("reason", ""), a.get("evidence", ""), a.get("notes", "")))
        text = norm(pdf_text(p["pdf_file"]))
        if a.get("evidence") and norm(a["evidence"])[:120] not in text:
            problem("evidence quote not found verbatim in the PDF text")
        if a["decision"] == "exclude":
            if a.get("reason") not in REASONS:
                problem(f"non-standard rejection reason: {a.get('reason')!r}")
            continue
        x = a["fields"]
        # Unnamed datasets get their own numbered placeholder; named new ones are shared across papers by name.
        names = []
        for d in x.get("new_datasets", []):
            if d["name"] == PLACEHOLDER:
                n_unnamed += 1
                d = dict(d, name=f"{PLACEHOLDER}-{n_unnamed}")
            elif d["name"] in known_datasets:  # proposed again although the catalogue has it: link to the existing record
                continue
            for u in d.get("url", []):
                if norm(re.sub(r"^\w+://(www\.)?", "", u)) not in text:
                    problem(f"dataset {d['name']!r}: URL not in the paper, verify: {u}")
            for c in d.get("signed_languages", []) + d.get("spoken_languages", []):
                if iso is not None and c not in iso:
                    problem(f"dataset {d['name']!r}: language code {c!r} is not in the UI's ISO 639-3 list")
            new_datasets.setdefault(d["name"], d)
            names.append(d["name"])
        datasets = [n for n in x["datasets"] if n != PLACEHOLDER] + [n for n in names if n.startswith(PLACEHOLDER)]
        for m in x.get("new_metrics", []):
            if m["name"] not in known_metrics:
                new_metrics.setdefault(m["name"], m)
        refs.append((pid, p["title"], datasets, x["metrics"]))  # checked once every proposal is known
        for v in x["area_of_slp"]:
            if v not in AREAS:
                problem(f"area not in the UI's list: {v!r}")
        for v in x["sub_area_of_slp"]:
            if v not in SUB_AREAS:
                problem(f"sub-area not in the UI's list: {v!r}")
        for k in YES_NO:
            if x[k] not in ("yes", "no"):
                problem(f"{k} is {x[k]!r}")
        for u in x["code_repos"] if isinstance(x["code_repos"], list) else []:
            if norm(re.sub(r"^\w+://(www\.)?", "", u)) not in text:
                problem(f"code repo not in the paper (found by search?), verify: {u}")
        if not (x["code_repos"] == "N/A" or isinstance(x["code_repos"], list) and x["code_repos"]):
            problem("code_repos must be a non-empty list or 'N/A'")
        if norm(x["textual_conclusion"])[:150] not in text:
            problem("textual_conclusion not found verbatim in the PDF text")
        for ref in re.findall(r"\b(Table|Figure|Fig\.)\s*(\d+)", x["what_to_reproduce"]):
            if not re.search(rf"{ref[0][:3].lower()}\w*?{ref[1]}(?!\d)", text):
                problem(f"what_to_reproduce names {' '.join(ref)}, not found in the PDF text")
        papers.append(dict(
            id=pid, pdf_url=p["pdf_url"], title=p["title"], year=p["year"], venue=venue_name(p), peer_reviewed="yes",
            code_repos=x["code_repos"], datasets=datasets, metrics=x["metrics"], status="needs_review", flag_reason="",
            rejection_reason="", status_history=[], area_of_slp=x["area_of_slp"], sub_area_of_slp=x["sub_area_of_slp"],
            main_experiment_has_ranking=x["main_experiment_has_ranking"], what_to_reproduce=x["what_to_reproduce"],
            compute_requirements=x["compute_requirements"] or "N/A", textual_conclusion=x["textual_conclusion"],
            includes_human_evaluation=x["includes_human_evaluation"], finalized_by="", copied_scores=x["copied_scores"],
            potential_ethical_concerns=x["potential_ethical_concerns"], comments=comment(pid, x.get("comments", ""))))
    for pid, title, datasets, metrics in refs:
        checks += [(pid, title, f"unknown dataset {n!r}") for n in datasets if n not in known_datasets and n not in new_datasets]
        checks += [(pid, title, f"unknown metric {n!r}") for n in metrics if n not in known_metrics and n not in new_metrics]
    used = {n for p in papers for n in p["datasets"] + p["metrics"]}
    new_datasets = {k: v for k, v in new_datasets.items() if k in used}
    new_metrics = {k: v for k, v in new_metrics.items() if k in used}
    out = HERE / "import"
    out.mkdir(exist_ok=True)
    dataset_fields = ("name", "license", "url", "comments", "signed_languages", "spoken_languages")
    blank = dict(available="", on_modal="", correspondence="", contact_dates=[], permission_to_reproduce="",
                 permission_model_weights="", assignees=[])
    (out / "datasets.json").write_text(json.dumps({"datasets": [dict({k: d.get(k, [] if k in ("url", "signed_languages", "spoken_languages") else "") for k in dataset_fields}, **blank)
                                                               for d in new_datasets.values()]}, indent=1, ensure_ascii=False) + "\n")
    (out / "metrics.json").write_text(json.dumps({"metrics": [{"name": m["name"], "url": m.get("url", []), "comments": m.get("comments", "")}
                                                             for m in new_metrics.values()]}, indent=1, ensure_ascii=False) + "\n")
    (out / "papers.json").write_text(json.dumps({"papers": papers}, indent=1, ensure_ascii=False) + "\n")
    for name, rws, head in (("screening.tsv", rows, ["paper_id", "title", "decision", "reason", "evidence", "notes"]),
                            ("checks.tsv", checks, ["paper_id", "title", "problem"])):
        with open(HERE / name, "w", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(head)
            w.writerows(rws)
    print(f"{len(rows)} annotated: {len(papers)} included, {len(rows) - len(papers)} excluded; "
          f"{len(new_datasets)} new datasets ({n_unnamed} unnamed), {len(new_metrics)} new metrics; {len(checks)} problems")
    for c in checks:
        print("  ", c[0][:10], c[2])


if __name__ == "__main__":
    main()
