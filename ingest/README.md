# Ingest into the review platform

Pre-filled review records for the [review platform](https://github.com/bricksdont/repro-sign-survey-backend), made
from the papers in `data/papers.json`. Every field is pre-filled by an annotation agent that read the full paper; a
human annotator checks each value on the platform.

## Result

| | papers |
|---|---:|
| in `data/papers.json`, published 2017–2026 | 966 |
| with a Semantic Scholar id and a public PDF that downloads, not yet on the platform (`candidates.json`) | 781 |
| **included: import files in `import/`** | **484** |
| excluded by the basic criteria (`screening.tsv`, not imported) | 297 |

Exclusions: no quantitative experiments 180, not sign language processing 100, not in English 9, specialized
hardware 8. Papers dropped before screening are in `excluded.tsv` with the reason (year, no public PDF, no Semantic
Scholar id, already on the platform).

## Files

- `annotations/<paper_id>.json`: one per paper. Decision, reason, a verbatim evidence quote, all review fields, and
  `notes` for the checker (doubts, alternatives considered). `notes` are not imported.
- `screening.tsv`: every paper's decision, reason, evidence and notes.
- `import/datasets.json`, `import/metrics.json`, `import/papers.json`: in the format of the backend's `seed.py`.
- `random_order.txt`: the candidate pool's ids in a random order (`shuffle.py`, fixed seed 20261218, so it can be
  redrawn identically). The first 100 lines are the random sample.
- `checks.tsv`: values a human should look at first (see below).
- `borderline.tsv`: the 55 included papers whose inclusion was a borderline call, with the reason. Each of them gets
  "Borderline call because <reason>." in its `comments`. All pre-filled `comments` start with "Discovery agent:".
  Radar papers are not counted as borderline: their experiments run on the released MultiMeDaLIS recordings and need
  no radar equipment.

## Importing

In this order, so that the papers' dataset and metric links resolve:

```sh
python3 seed.py --collection datasets --data import/datasets.json
python3 seed.py --collection metrics  --data import/metrics.json
python3 seed.py --collection papers   --data import/papers.json --strict
```

New unnamed datasets are called `unnamed-needs-pocketbase-id-<n>`. Before importing, replace each with a fresh
`unnamed-<id>` in both `import/datasets.json` and `import/papers.json`.

Tested against a local PocketBase with the backend's migrations, loaded with the platform's datasets and metrics as of
2026-12-15: all records are created, and the papers exported back from it are identical to `import/papers.json`.

## Checks (`checks.tsv`)

- URLs of new datasets and code repositories that do not appear in the paper (found by web search): verify.
- Sub-areas and areas not in the UI's suggestion lists (free-form, used where no listed value fits).
- 7 textual conclusions and 11 evidence quotes are reported as not verbatim. They are verbatim; the PDF text
  extraction interrupts those sentences with figure, table or footnote text.

## How it was made

1. `candidates.py`: selects papers and downloads their PDFs (cache, not committed); `pdftext.swift` extracts text,
   `pdfpage.swift` renders a page when a table is garbled.
2. Annotation agents (Claude), six papers each, following written instructions derived from the project's basic
   criteria and annotation guidelines, matching names against the platform's catalogues and against names proposed
   earlier in the run.
3. Table re-check: the 82 papers whose notes said a table or figure was garbled in the extracted text were checked
   again against rendered page images. 16 got more precise `what_to_reproduce` pointers; no other field changed.
4. `consolidate.py`: merges names proposed twice, shortens free-form sub-areas, applies conventions decided during
   the run to earlier papers.
5. `build.py`: writes the import files and runs the checks (quotes and table references against the paper text,
   names, ISO 639-3 codes, URLs).
