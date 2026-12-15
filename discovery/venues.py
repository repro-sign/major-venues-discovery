"""Which venues are in scope, and how DBLP keys and free-text venue names map to them."""
import re

# label: DBLP key prefixes. Written venue names (from Semantic Scholar) are matched by S2_NAMES below.
VENUES = {
    "CVPR": ["conf/cvpr/"], "ICCV": ["conf/iccv/"], "ECCV": ["conf/eccv/"], "WACV": ["conf/wacv/"], "ACCV": ["conf/accv/"],
    "BMVC": ["conf/bmvc/"], "FG": ["conf/fgr/"], "NeurIPS": ["conf/nips/"], "ICML": ["conf/icml/"], "ICLR": ["conf/iclr/"],
    "AISTATS": ["conf/aistats/"], "COLM": ["conf/colm/"], "AAAI": ["conf/aaai/"], "IJCAI": ["conf/ijcai/"], "ACM MM": ["conf/mm/"],
    "TPAMI": ["journals/pami/"], "IJCV": ["journals/ijcv/"], "TMLR": ["journals/tmlr/"], "JMLR": ["journals/jmlr/"],
}
JOURNALS = {"TPAMI", "IJCV", "TMLR", "JMLR"}
# Venues whose papers go into data/papers.json; each paper keeps its venue label, so any subset can be filtered later.
# "Sign-Lang@LREC" is the 2004-2018 LREC sign language workshop series (later editions are in the ACL Anthology).
# "SLTAT" is the Sign Language Translation and Avatar Technology workshop wherever it was held (ICASSP, ACM IVA, HCI
# International); its 2022 edition is in the ACL Anthology. Anything else a harvester finds stays in data/candidates.json only.
# Every venue in the ACL Anthology is in scope as well (merge.py: in_acl_anthology).
IN_SCOPE = {"SLRTP", "Sign-Lang@LREC", "SLTAT", *VENUES}


def label(name, dblp_key):
    """(venue, track) of a DBLP record, or None when out of scope. name is its booktitle or journal."""
    v = next((v for v, prefixes in VENUES.items() if dblp_key.startswith(tuple(prefixes))), None)
    # DBLP files ICLR 2013-2016 under arXiv keys (journals/corr/...) with booktitle "ICLR"; no other in-scope venue is filed so.
    if dblp_key.startswith("journals/corr/") and re.match(r"ICLR\b", name):
        v = "ICLR"
    if not v:
        return None
    return v, "journal" if v in JOURNALS else "workshop" if re.search(r"workshop(?! on applications of computer vision)", name, re.I) else "main"


assert label("ICLR (Workshop Poster)", "journals/corr/BuchacaRMD13") == ("ICLR", "workshop")
assert label("CoRR", "journals/corr/abs-2007-12402") is None
assert label("WACV Workshops", "conf/wacv/X21") == ("WACV", "workshop") and label("WACV", "conf/wacv/X21") == ("WACV", "main")
assert label("IEEE Trans. Pattern Anal. Mach. Intell.", "journals/pami/X07") == ("TPAMI", "journal")


# Semantic Scholar venue strings, matched in full: its loose names put "International Conference on Computer Vision,
# Image and Deep Learning" next to ICCV and "LatinX in AI at NeurIPS" next to NeurIPS.
_Y = r"(?:proceedings\.? (?:of (?:the )?)?)?(?:\d{4} )?(?:\w+ )?(?:ieee(?:/cvf)? )?(?:computer society )?(?:\w+ )?"
S2_NAMES = {
    "CVPR": _Y + r"conference on computer vision and pattern recognition(?: ?-? ?(?:workshops?|findings)\b.*| \(cvprw?\))?|computer vision and pattern recognition",
    "ICCV": _Y + r"international conference on computer vision(?: workshops?\b.*| \(.*)?|proceedings ieee iccv workshop\b.*",
    "ECCV": r"european conference on computer vision|eccv workshops?",
    "WACV": r"(?:\d{4} )?ieee(?:/cvf)? (?:workshop/)?winter conference on applications of computer vision(?: workshops?\b.*| \(wacvw?\))?|ieee workshop on applications of computer vision",
    "ACCV": r"asian conference on computer vision",
    "BMVC": r"(?:proceedings of the )?british machine vision conference(?: \d{4})?",
    "FG": _Y + r"international conference on automatic face (?:&|and) gesture recognition\b.*|face and gesture \d{4}",
    "NeurIPS": r"neural information processing systems",
    "ICML": r"international conference on machine learning",
    "ICLR": r"international conference on learning representations",
    "AISTATS": r"international conference on artificial intelligence and statistics",
    "COLM": r"conference on language modeling",
    "AAAI": r"aaai conference on artificial intelligence|aaai/iaai",
    "IJCAI": r"international joint conference on artificial intelligence",
    "ACM MM": r"acm multimedia|proceedings of the \w+ acm international conference on multimedia",
    "TPAMI": r"ieee transactions on pattern analysis and machine intelligence",
    "IJCV": r"international journal of computer vision",
    "TMLR": r"trans(?:actions on|\.) mach(?:ine|\.) learn(?:ing|\.) res(?:earch|\.)?",
    "JMLR": r"journal of machine learning research",
}


def label_s2(venue, dblp_key=""):
    """(venue, track) for a Semantic Scholar record, or None. A conference DBLP key decides; otherwise the full name."""
    if dblp_key and not dblp_key.startswith("journals/corr/"):
        return label(venue, dblp_key)
    for v, rx in S2_NAMES.items():
        if re.fullmatch(rx, venue.strip(), re.I):
            track = "journal" if v in JOURNALS else "workshop" if re.search(r"workshop(?!/winter)", venue, re.I) and v != "WACV" or re.search(r"wacv\s*workshop|applications of computer vision workshop", venue, re.I) else "findings" if re.search(r"findings", venue, re.I) else "main"
            return v, track
    return None
