# Sign language processing papers at major venues

A list of sign language processing papers published at a fixed set of NLP, computer vision and machine learning
venues, with metadata, Semantic Scholar links and PDF links.

**Main result: [`data/papers.json`](data/papers.json)**: 1,463 papers, one JSON object each.
Browsable overview with venue, track, year, dataset and text filters, and tabs for the initial pool, the candidate pool kept for the review platform and the random sample: [`overview.html`](overview.html)
([open it here](https://repro-sign.github.io/major-venues-discovery/overview.html)).

Semantic Scholar is used only to help find papers and to add links. It is not a source of venues: a paper is
listed only if it appeared at one of the venues below.

## Venues in scope

Every paper carries a `venue`, a `track` and a `year`, so the list can be filtered.

**ACL Anthology.** Everything in the [ACL Anthology](https://aclanthology.org) is in scope: 619 papers from
74 venues. Each paper is labelled with its own conference, journal or workshop, taken from the Anthology's venue
metadata (for example ACL, EMNLP with `track: "findings"`, LREC, LREC-COLING, WSLP, AT4SSL, CL with `track: "journal"`).
`in_acl_anthology: true` and `ids.acl` keep the fact that a paper is in the Anthology. Largest venues: Sign-Lang@LREC 165, LREC 89, ACL 49, WSLP 35, EMNLP 31, JEP/TALN/RECITAL 19, SLTAT 19, MTSummit 18, LREC-COLING 18, SLPAT 12, EAMT 11, NAACL 11, WMT 11, AT4SSL 10, TAL 10, PACLIC 7.
Old workshops that have no venue of their own in the Anthology are labelled with their title.

**Other venues** (844 papers outside the Anthology; Sign-Lang@LREC and SLTAT counts include their Anthology editions):

| `venue` | What it covers | Papers | Years |
|---|---|---:|---|
| Sign-Lang@LREC | LREC workshops on the Representation and Processing of Sign Languages: 2004–2018 from [sign-lang.uni-hamburg.de](https://www.sign-lang.uni-hamburg.de/lrec/), 2020 on from the ACL Anthology | 422 | 2004–2026 |
| SLTAT | Sign Language Translation and Avatar Technology workshops, wherever they were held (2022 from the ACL Anthology) | 125 | 2011–2025 |
| CVPR | incl. workshops | 105 | 1996–2026 |
| FG | IEEE Automatic Face and Gesture Recognition | 77 | 1996–2026 |
| ICCV | incl. workshops | 61 | 1995–2025 |
| ECCV | incl. workshops | 44 | 2004–2026 |
| ACM MM | ACM Multimedia | 31 | 2002–2026 |
| BMVC |  | 28 | 1995–2026 |
| SLRTP | Sign Language Recognition, Translation & Production workshops (ECCV 2020, ECCV 2022, CVPR 2025) | 24 | 2020–2025 |
| AAAI |  | 22 | 2018–2026 |
| TPAMI | journal | 15 | 1998–2026 |
| WACV | incl. workshops | 15 | 2005–2026 |
| NeurIPS | incl. Datasets & Benchmarks | 14 | 2020–2025 |
| ACCV |  | 12 | 1998–2026 |
| IJCAI |  | 12 | 2007–2026 |
| IJCV | journal | 9 | 2011–2026 |
| ICLR |  | 6 | 2023–2026 |
| JMLR | journal | 3 | 2012–2013 |
| COLM |  | 1 | 2026 |
| TMLR | journal | 1 | 2026 |
| ICML | incl. workshops in PMLR | 1 | 2024 |
| AISTATS |  | 0 |  |

Outside the Anthology, a workshop held at a conference is labelled with that conference (`venue: "CVPR"`,
`track: "workshop"`), except for the three sign language workshop series SLRTP, SLTAT and Sign-Lang@LREC, which have
their own label wherever they were held, in or outside the Anthology. The `series` field names a sign language workshop
series across hosts (SLTAT, Sign-Lang@LREC, SLRTP, AT4SSL, WSLP, MSLR).

## Fields

| Field | |
|---|---|
| `id` | stable id: `acl:…`, `doi:…`, `dblp:…`, `arxiv:…`, `s2:…`, or `title:<venue>:<year>:<title>` |
| `title`, `authors`, `abstract` | `abstract` is empty for 360 papers, mostly older workshop papers |
| `year` | year of publication (integer) |
| `venue`, `track`, `venue_name` | conference, journal or workshop (see above); `main`, `workshop`, `workshop-nonarchival`, `findings`, `journal`, `datasets`, `student`, `demo`, `industry`; and the full proceedings or volume name |
| `in_acl_anthology` | true when the paper is in the ACL Anthology |
| `series` | sign language workshop series, or empty |
| `url`, `pdf_url` | the official page, and a PDF: official, else arXiv, else Semantic Scholar's open-access PDF (1,300 papers have one) |
| `doi`, `arxiv_id`, `openreview_id`, `ids` | identifiers (`ids` holds ACL Anthology, DBLP and Semantic Scholar ids, and nothing else) |
| `semantic_scholar` | `{id, url, open_access_pdf}`, for 1,300 papers |
| `sources` | the harvesters that found the paper |
| `matched` | the search terms that matched (`title:` = matched in the title only) |
| `all_volume` | true when the whole volume is a sign language workshop |
| `screening` | `{decision, reason}` |

Other files:
- `data/candidates.json`: all 1,861 candidates, including the 398 excluded ones with the reason.
- `data/coverage.json`: every volume or year that was scanned, how many papers it listed and how many matched, with
  notes on what could not be reached.
- `data/out_of_scope_venues.json`: other venues with many sign language papers (from DBLP), not included.
- `data/raw/`: each harvester's output. `data/screening/`: screening criteria and decisions.

## Method

1. **Harvest** each venue from its official proceedings site and keep every paper whose title or abstract matches a
   broad search pattern (`discovery/common.py`): sign language, signer, fingerspelling, gloss, SignWriting,
   HamNoSys, dataset names such as WLASL, PHOENIX-2014T or How2Sign, model names like Sign*, and more.
   | Script | Source |
   |---|---|
   | `acl_anthology.py` | the ACL Anthology's XML ([acl-org/acl-anthology](https://github.com/acl-org/acl-anthology)) |
   | `cvf.py` | CVF Open Access (CVPR, ICCV, WACV, ACCV, and their workshops) |
   | `ecva.py` | ECVA (ECCV 2018+) |
   | `bmvc.py` | BMVA proceedings |
   | `neurips.py` | papers.nips.cc |
   | `pmlr.py` | PMLR (ICML, AISTATS, workshops) |
   | `iclr_tmlr_colm.py` | ICLR, TMLR, COLM sites |
   | `aaai_ijcai.py` | AAAI (OJS) and IJCAI proceedings |
   | `slrtp.py`, `signlang_lrec.py`, `other_workshops.py` | sign language workshop sites (SLRTP, Sign-Lang@LREC, SLTAT, ChaLearn, MSLR, GenSign) |
   | `dblp.py` | the full DBLP dump, for every venue (titles only), and for venues without an open proceedings site (FG, ACM MM, TPAMI, IJCV, JMLR, older years) |
   | `semantic_scholar.py` | Semantic Scholar search, kept only when its venue is in scope |
2. **Merge** (`merge.py`): records are joined by DOI, arXiv, ACL, DBLP or Semantic Scholar id, URL, or the same
   title at the same venue within a year. The official harvester's record wins over DBLP and Semantic Scholar.
3. **Screen**: papers in sign language workshops and papers whose title names sign language are included. Every
   other candidate was read and decided by hand, by the criteria in
   [`data/screening/CRITERIA.md`](data/screening/CRITERIA.md). Papers found only through Semantic Scholar were also
   checked against an official source to confirm their venue.
4. **Link** (`link.py`): Semantic Scholar ids are looked up by DOI, arXiv or ACL id, and by exact title for the rest.

## Rerunning

Python 3.11, standard library only. Downloads are cached in `cache/` (not in the repo; the DBLP dump is 1.1 GB).

```sh
for s in acl_anthology cvf ecva bmvc neurips pmlr iclr_tmlr_colm aaai_ijcai slrtp signlang_lrec other_workshops dblp semantic_scholar; do
  python3 discovery/$s.py
done
python3 discovery/merge.py
python3 discovery/link.py       # key from SEMANTIC_SCHOLAR_KEY or .env; --ids-only without a key
python3 discovery/overview.py
```

`python3 tests/test_merge.py` checks which records the merge joins into one paper; run it after changing `merge.py`.

New decisions go in a new `data/screening/*.tsv` file (`id`, `title`, `decision`, `reason`); later files win.

## Known gaps

- **No accessibility or HCI venues** (ASSETS, CHI, HCI International, ICCHP, …): see [Venues not included](#venues-not-included).

- **163 papers have no Semantic Scholar link**: neither their identifiers nor a title search found them. Most are Sign-Lang@LREC (107), SLTAT (29) and CVPR (20); many older workshop papers are not in Semantic Scholar.
  Links found by title (a match of at least 92% similarity) were not checked one by one.
- **OpenReview-only papers** were not reached, because OpenReview now shows an anti-bot check: ICLR 2017, and ICLR
  and COLM workshops. DBLP covers the ICLR 2017 titles.
- **ECCV 2026** is not on ECVA yet; its papers come from DBLP and Semantic Scholar.
- **SLTAT 2011 (Berlin)**: its programme was never archived.
- **One ICCV 2025 workshop page** refused access (HTTP 403).
- **ICML before 2013** is not on PMLR; DBLP covers those titles.
- **FG, ACM MM, TPAMI, IJCV and JMLR** are searched by title only, through DBLP, plus by Semantic Scholar abstracts.
  A paper about sign language whose title doesn't say so can be missed there.
- "Russian Sign Language Learning Simulator" (FG 2024) is a one-page entry, probably a demo, but is labelled `main`.

## Venues not included

This list covers NLP, computer vision and machine learning venues only. **Accessibility and HCI venues are not
covered**, though they publish many sign language papers. These include ASSETS, CHI, HCI International, ICCHP and
Universal Access in the Information Society. Some signal processing, speech, gesture and general-purpose journal
venues are also left out. Studies built on this list therefore under-represent work on sign language technology for
and with deaf users: user studies, interaction design and accessibility evaluations.

Counts of DBLP titles that match the search pattern (`data/out_of_scope_venues.json`):

| Venue | Papers |
|---|---:|
| HCI International | 163 |
| ASSETS | 156 |
| IEEE Access | 138 |
| CHI | 124 |
| Multimedia Tools and Applications | 96 |
| ICCHP | 93 |
| Sensors | 78 |
| ICASSP | 71 |
| Universal Access in the Information Society | 67 |
| Gesture Workshop | 50 |
| INTERSPEECH | 50 |
| ICPR | 35 |
