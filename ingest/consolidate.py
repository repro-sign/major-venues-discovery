"""One-off consistency pass over ingest/annotations/*.json after all agents finished (2026-12-18).
Merges duplicate names that different agents proposed in parallel, shortens long free-form sub-areas, applies
conventions decided during the run to papers annotated before the convention existed. Idempotent; run before build.py."""
import glob, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACEHOLDER = "unnamed-needs-pocketbase-id"

DATASETS = {  # proposed name -> name to use
    "ASLLRP Sign Bank": "ASLLRP SignBank",
    "SRF DSGS Daily News Broadcast": "SRF DSGS Daily news broadcast: video and original subtitle data",
    "K-RSL": "KRSL20",  # same 20-class Kazakh-Russian SL data
    "Google - Isolated Sign Language Recognition": "Google ASL Signs (GISLR)",
}
INVENTED = {"SignWriting DGS dictionary", "DGS Kinect 40"}  # names not used by the data's creators
METRICS = {
    "Spearman rank correlation coefficient": "correlation",
    "Pearson correlation coefficient": "correlation",
    "MAEJ": "MAE",
}
SUB_AREAS = {
    "Non-manual marker (headshake) detection in continuous signing videos": "Non-manual marker detection",
    "Phonological feature extraction and retrieval of two-handed signs": "Phonological feature prediction",
    "Torso movement prediction for signing avatar": "Torso motion prediction",
    "HamNoSys-to-pose (3D SMPL-X mesh motion)": "HamNoSys-to-pose",
    "Sign segmentation (category-agnostic, source-free domain adaptation)": "Sign segmentation",
    "Sign spotting in continuous signing videos using isolated dictionary sign videos as queries": "Sign spotting",
    "Sign boundary detection in continuous signing videos": "Sign segmentation",
    "evaluation metric": "Evaluation metric",
    "Evaluation metric for text-to-sign production": "Evaluation metric",
    "Syllable well-formedness classification from hand-coded phonological features": "Phonological well-formedness classification",
    "Video-based sign language dictionary search": "Dictionary sign search",
    "Sign language assessment of continuous sentences": "Signing assessment",
    "Cross-lingual keyword search (written-language queries in continuous signing videos)": "Keyword search",
    "Dictionary-based sign spotting": "Sign spotting",
    "Fingerspelling detection in continuous signing videos": "Fingerspelling detection",
    "Sign segmentation (BIO tagging) in continuous signing videos": "Sign segmentation",
    "Utterance segmentation evaluation (prosodic vs syntactic vs translation units)": "Sentence segmentation",
    "Clause-like unit (sentence) segmentation, BIO tagging of continuous signing video": "Sentence segmentation",
    "Video-to-illustration (sign dictionary illustrations)": "Video-to-illustration",
    "Automatic annotation of lexical signs (frame-level classification) in continuous signing videos": "Sign spotting",
    "Anonymization (pose-to-pose)": "Anonymization",
    "Text-to-video retrieval": "Sign-text retrieval",
    "iconicity rating": "Iconicity rating",
}
# Production papers scored by back-translation keep only the production area (pilot convention).
PRODUCTION = {"Text-to-pose", "Gloss-to-pose", "HamNoSys-to-pose", "Pose-to-video", "Text-to-video", "Gloss-to-video",
              "Audio-to-pose", "Word-to-pose", "Description-to-pose"}
# "hearing-impaired" alone is not an ethical concern (rule from 2026-12-17); papers flagged only for it.
ETHICS_NO = {"dc7c3e32"}


def dedup(xs):
    return list(dict.fromkeys(xs))


changed = 0
for f in sorted(glob.glob(str(HERE / "annotations/*.json"))):
    a = json.load(open(f))
    before = json.dumps(a, sort_keys=True)
    x = a.get("fields") or {}
    if a["decision"] == "include":
        for d in x.get("new_datasets", []):
            if d["name"] in INVENTED:
                d["name"] = PLACEHOLDER
            d["name"] = DATASETS.get(d["name"], d["name"])
        x["datasets"] = dedup(PLACEHOLDER if n in INVENTED else DATASETS.get(n, n) for n in x["datasets"])
        x["new_datasets"] = [d for i, d in enumerate(x.get("new_datasets", []))
                             if d["name"] == PLACEHOLDER or d["name"] not in [e["name"] for e in x["new_datasets"][:i]]]
        x["metrics"] = dedup(METRICS.get(n, n) for n in x["metrics"])
        x["new_metrics"] = [m for m in x.get("new_metrics", []) if m["name"] not in METRICS]
        x["sub_area_of_slp"] = dedup(SUB_AREAS.get(s, s) for s in x["sub_area_of_slp"])
        if "Generation / production" in x["area_of_slp"] and "Translation" in x["area_of_slp"] \
                and set(x["sub_area_of_slp"]) <= PRODUCTION and x["sub_area_of_slp"]:
            x["area_of_slp"].remove("Translation")
        if a["paper_id"][:8] in ETHICS_NO:
            x["potential_ethical_concerns"] = "no"
        x.pop("notes", None) if not x.get("notes") else None
    if json.dumps(a, sort_keys=True) != before:
        Path(f).write_text(json.dumps(a, indent=1, ensure_ascii=False) + "\n")
        changed += 1
print(changed, "annotation files changed")
