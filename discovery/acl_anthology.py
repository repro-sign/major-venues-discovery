"""ACL Anthology, every volume, from its official XML metadata. Papers: title and abstract match, plus whole sign language volumes."""
import re, subprocess
import xml.etree.ElementTree as ET
from common import CACHE, matches, record, save

REPO = CACHE / "acl-anthology"
text = lambda e: "".join(e.itertext()) if e is not None else ""

if not REPO.exists():
    CACHE.mkdir(exist_ok=True)
    subprocess.run(["git", "clone", "-q", "--depth=1", "--filter=blob:none", "--sparse", "https://github.com/acl-org/acl-anthology", REPO], check=True)
    subprocess.run(["git", "-C", REPO, "sparse-checkout", "set", "data/xml"], check=True)

records, coverage = [], []
for f in sorted((REPO / "data/xml").glob("*.xml")):
    root = ET.parse(f).getroot()
    cid = root.get("id")
    for vol in root.findall("volume"):
        name, year = text(vol.find("meta/booktitle")), int(text(vol.find("meta/year")))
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
                source="acl_anthology", title=title, abstract=abstract, year=year, venue="ACL Anthology", venue_name=name,
                authors=[f"{text(a.find('first'))} {text(a.find('last'))}" for a in p.findall("author")],
                url=f"https://aclanthology.org/{pid}/", doi=text(p.find("doi")), all_volume=whole, ids={"acl": pid},
                pdf_url=f"https://aclanthology.org/{pid}.pdf"))
        if len(records) > n0:
            coverage.append(dict(venue="ACL Anthology", year=year, track=f"{cid}-{vol.get('id')}", listed=len(papers), matched=len(records) - n0, url=f"https://aclanthology.org/volumes/{cid}-{vol.get('id')}/", note=name))
save("acl_anthology", records, coverage)
