"""Which venues are in scope, and how DBLP keys and free-text venue names map to them."""
import re

# label: (DBLP key prefixes, regex on free-text venue names)
VENUES = {
    "CVPR": (["conf/cvpr/"], r"computer vision and pattern recognition(?! workshop)|^CVPR"),
    "ICCV": (["conf/iccv/"], r"(?<!asian )(?<!european )(?<!winter )international conference on computer vision(?! theory| and graphics| systems)|^ICCV\b"),
    "ECCV": (["conf/eccv/"], r"european conference on computer vision|^ECCV"),
    "WACV": (["conf/wacv/"], r"winter conference on applications of computer vision|workshop on applications of computer vision|^WACV"),
    "ACCV": (["conf/accv/"], r"asian conference on computer vision|^ACCV"),
    "BMVC": (["conf/bmvc/"], r"british machine vision conference|^BMVC"),
    "FG": (["conf/fgr/"], r"automatic face (?:and|&) gesture recognition|^FG\b"),
    "NeurIPS": (["conf/nips/"], r"neural information processing systems|^(?:NeurIPS|NIPS)\b"),
    "ICML": (["conf/icml/"], r"^(?:proceedings of the )?(?:\S+ )?international conference on machine learning(?!.*(?:and|,))|^ICML\b"),
    "ICLR": (["conf/iclr/"], r"learning representations|^ICLR\b"),
    "AISTATS": (["conf/aistats/"], r"artificial intelligence and statistics|^AISTATS"),
    "COLM": (["conf/colm/"], r"conference on language modeling|^COLM\b"),
    "AAAI": (["conf/aaai/"], r"AAAI conference on artificial intelligence|^AAAI\b"),
    "IJCAI": (["conf/ijcai/"], r"international joint conferences? on artificial intelligence|^IJCAI"),
    "ACM MM": (["conf/mm/"], r"^(?:proceedings of the .*)?ACM (?:international conference on )?multimedia$|ACM international conference on multimedia(?! retrieval| asia)"),
    "TPAMI": (["journals/pami/"], r"pattern analysis and machine intelligence|^TPAMI"),
    "IJCV": (["journals/ijcv/"], r"international journal of computer vision"),
    "TMLR": (["journals/tmlr/"], r"transactions on machine learning research|^Trans\. Mach\. Learn\. Res"),
    "JMLR": (["journals/jmlr/"], r"journal of machine learning research|^J\. Mach\. Learn\. Res"),
}
JOURNALS = {"TPAMI", "IJCV", "TMLR", "JMLR"}
# Venues whose papers go into data/papers.json; each paper keeps its venue label, so any subset can be filtered later.
# "Sign-Lang@LREC" is the 2004-2018 LREC sign language workshop series (later editions are in the ACL Anthology).
# "SLTAT" is the Sign Language Translation and Avatar Technology workshop wherever it was held (ICASSP, ACM IVA, HCI
# International); its 2022 edition is in the ACL Anthology. Anything else a harvester finds stays in data/candidates.json only.
# Every venue in the ACL Anthology is in scope as well (merge.py: in_acl_anthology).
IN_SCOPE = {"SLRTP", "Sign-Lang@LREC", "SLTAT", *VENUES}


def label(name, dblp_key="", journal=""):
    """(venue, track) or None when out of scope. ACL papers come from the Anthology itself."""
    for v, (prefixes, rx) in VENUES.items():
        if dblp_key and not dblp_key.startswith("journals/corr") :
            if not dblp_key.startswith(tuple(prefixes)):
                continue
        elif not any(re.search(rx, s, re.I) for s in (name, journal) if s):
            continue
        ws = re.search(r"workshop(?! on applications of computer vision)", name, re.I)
        return v, "journal" if v in JOURNALS else "workshop" if ws else "main"
    return None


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
