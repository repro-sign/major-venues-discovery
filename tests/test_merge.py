"""Which records merge.group() joins into one paper. Cases are the merge bugs found so far. Run: python3 tests/test_merge.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "discovery"))
from merge import group


def rec(source, title, venue="CVPR", year=2020, doi="", arxiv_id="", url="", shared_url=False, **ids):
    return dict(source=source, title=title, venue=venue, year=year, doi=doi, arxiv_id=arxiv_id, url=url,
                shared_url=shared_url, ids=ids)


def sizes(records):
    return sorted(len(g) for g in group(records))


# Same title, venue and year: one paper, whichever sources found it.
assert sizes([rec("cvf", "Sign Language Transformers for Translation"),
              rec("dblp", "Sign language transformers for translation.", year=2021, dblp="conf/cvpr/X20")]) == [2]

# Two different DOIs are two papers, even with the same title (two "Program of the 1981 ACL/LSA Sessions").
assert sizes([rec("dblp", "Program of the 1981 ACL/LSA Sessions", doi="10.1/a"),
              rec("dblp", "Program of the 1981 ACL/LSA Sessions", doi="10.1/b")]) == [1, 1]

# A listing page shared by several papers of one source does not join them (SLTAT programmes).
assert sizes([rec("other_workshops", "Avatar Signing for Deaf Users Study", venue="SLTAT", url="https://x/program", shared_url=True),
              rec("other_workshops", "A Corpus of German Sign Language Study", venue="SLTAT", url="https://x/program", shared_url=True)]) == [1, 1]

# Two Semantic Scholar ids for one paper do not keep it apart when the DOI agrees (IJCV 2014).
assert sizes([rec("dblp", "Automatic and Efficient Human Pose Estimation for Sign Language Videos", venue="IJCV", year=2014,
                  doi="10.1007/s11263-013-0672-6", dblp="journals/ijcv/CharlesPEZ14"),
              rec("semantic_scholar", "Automatic and efficient human pose estimation for sign language videos", venue="IJCV", year=2013,
                  doi="10.1007/s11263-013-0672-6", s2="213a"),
              rec("semantic_scholar", "Automatic and Efficient Human Pose Estimation for Sign Language Videos", venue="IJCV", year=2014,
                  doi="10.1007/s11263-013-0672-6", s2="08c4", dblp="journals/ijcv/CharlesPEZ14")]) == [3]

# A wrong DOI from Semantic Scholar does not keep a paper apart from its DBLP record (TPAMI 2007).
assert sizes([rec("dblp", "Joint Optimization of Word Alignment and Epenthesis Generation", venue="TPAMI", year=2007,
                  doi="10.1109/tpami.2007.250597", dblp="journals/pami/X07"),
              rec("semantic_scholar", "Joint Optimization of Word Alignment and Epenthesis Generation", venue="TPAMI", year=2007,
                  doi="10.1109/tpami.2007.15", s2="abc")]) == [2]

# An arXiv DOI names the preprint: from any source, it never blocks the published paper's DOI (ECCV 2020 BSL-1K).
assert sizes([rec("ecva", "BSL-1K: Scaling up co-articulated sign language recognition", venue="ECCV", doi="10.1007/978-3-030-58621-8_3"),
              rec("other_workshops", "BSL-1K: Scaling up co-articulated sign language recognition", venue="ECCV",
                  doi="10.48550/arxiv.2007.12131", arxiv_id="2007.12131")]) == [2]

# A journals/corr DBLP key is the preprint's entry and does not block the conference key.
assert sizes([rec("dblp", "Fully Convolutional Networks for Continuous Sign Language Recognition", venue="ECCV", dblp="conf/eccv/ChengYCT20"),
              rec("semantic_scholar", "Fully Convolutional Networks for Continuous Sign Language Recognition", venue="ECCV",
                  dblp="journals/corr/abs-2007-12402", s2="6af0")]) == [2]

print("merge tests passed")
