"""ACL Anthology, every volume, from its official XML metadata. Papers: title and abstract match, plus whole sign language volumes.
venue is the conference, journal or workshop the volume belongs to (ACL, LREC-COLING, WSLP, ...), from the Anthology's own
venue metadata; ids["acl"] and the in_acl_anthology field of the merged output keep where the paper came from."""
import json, re, subprocess
import xml.etree.ElementTree as ET
from common import CACHE, matches, record, save

REPO = CACHE / "acl-anthology"
text = lambda e: "".join(e.itertext()) if e is not None else ""

if not REPO.exists():
    CACHE.mkdir(exist_ok=True)
    subprocess.run(["git", "clone", "-q", "--depth=1", "--filter=blob:none", "--sparse", "https://github.com/acl-org/acl-anthology", REPO], check=True)
    subprocess.run(["git", "-C", REPO, "sparse-checkout", "set", "data/xml", "data/json"], check=True)
VENUES = json.load(open(REPO / "data/json/venues.json"))
# Sign language workshop series keep the label they have outside the Anthology too.
SAME_AS = {"signlang": "Sign-Lang@LREC", "sltat": "SLTAT"}
acronym = lambda v: SAME_AS.get(v) or VENUES[v]["acronym"]


def venue_of(cid, vid, venues, name):
    """(venue, track) of one Anthology volume."""
    own = [v for v in venues if v != "ws"]
    if own == ["findings"]:  # 2023.findings-emnlp: Findings of EMNLP
        return acronym(vid.split("-")[0] if vid in VENUES or vid.split("-")[0] in VENUES else "findings"), "findings"
    if not own:  # a workshop with no venue of its own: the collection id names it (2021.at4ssl), else the volume title does
        code = cid.split(".", 1)[1] if "." in cid else ""
        return (acronym(code) if code in VENUES else re.sub(r"^Proceedings of (?:the )?", "", name) or f"Workshop {cid}-{vid}"), "workshop"
    venue = "-".join(acronym(v) for v in own)
    if any(VENUES[v].get("type") == "journal" for v in own):
        return venue, "journal"
    if re.search(r"srw|student", vid, re.I) or re.search(r"student research workshop", name, re.I):
        return venue, "student"
    if "ws" in venues or any(VENUES[v].get("type") == "workshop" for v in own):
        return venue, "workshop"
    for track in ("demo", "industry", "tutorial"):
        if track in vid.lower():
            return venue, track
    return venue, "main"


for args, want in [(("2023.findings", "emnlp", ["findings"], ""), ("EMNLP", "findings")),
                   (("2024.lrec", "main", ["lrec", "coling"], ""), ("LREC-COLING", "main")),
                   (("2025.acl", "srw", ["acl", "ws"], ""), ("ACL", "student")),
                   (("2021.at4ssl", "1", ["ws"], ""), ("AT4SSL", "workshop")),
                   (("2024.signlang", "1", ["signlang", "ws"], ""), ("Sign-Lang@LREC", "workshop")),
                   (("W04", "22", ["ws"], "Proceedings of the Workshop on Multilingual Linguistic Resources"), ("Workshop on Multilingual Linguistic Resources", "workshop")),
                   (("J98", "1", ["cl"], ""), ("CL", "journal")), (("2024.emnlp", "demo", ["emnlp"], ""), ("EMNLP", "demo"))]:
    assert venue_of(*args) == want, (args, venue_of(*args))

records, coverage = [], []
for f in sorted((REPO / "data/xml").glob("*.xml")):
    root = ET.parse(f).getroot()
    cid = root.get("id")
    for vol in root.findall("volume"):
        name, year = re.sub(r"\s+", " ", text(vol.find("meta/booktitle"))).strip(), int(text(vol.find("meta/year")))
        venue, track = venue_of(cid, vol.get("id"), [x.text for x in vol.findall("meta/venue")], name)
        whole = bool(re.search(r"sign(ed)?( and spoken)? lang|langues? des signes", name, re.I))
        papers, n0 = vol.findall("paper"), len(records)
        for p in papers:
            title, abstract = text(p.find("title")), text(p.find("abstract"))
            if not (whole or matches(title, abstract)):
                continue
            v, n = vol.get("id"), p.get("id")
            if not re.fullmatch(r"[A-Z]\d\d", cid):
                pid = f"{cid}-{v}.{n}"
            elif cid[0] == "W" or cid == "C69" or (cid == "D19" and int(v) >= 5):
                pid = f"{cid}-{int(v):02d}{int(n):02d}"
            else:
                pid = f"{cid}-{v}{int(n):03d}"
            records.append(record(
                source="acl_anthology", title=title, abstract=abstract, year=year, venue=venue, track=track, venue_name=name,
                authors=[f"{text(a.find('first'))} {text(a.find('last'))}" for a in p.findall("author")],
                url=f"https://aclanthology.org/{pid}/", doi=text(p.find("doi")), all_volume=whole, ids={"acl": pid},
                pdf_url=f"https://aclanthology.org/{pid}.pdf"))
        if len(records) > n0:
            coverage.append(dict(venue=venue, year=year, track=track, volume=f"{cid}-{vol.get('id')}", collection="ACL Anthology", listed=len(papers), matched=len(records) - n0, url=f"https://aclanthology.org/volumes/{cid}-{vol.get('id')}/", note=name))
save("acl_anthology", records, coverage)
