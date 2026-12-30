# PD-L1 Counting Desk

**Live demo:** https://digital-pathology-pdl1.vercel.app

Score PD-L1 three ways from the same labelled cells, correct a cell and watch the scores move, and see how many cells it takes before a score near a cut-off can be trusted.

Research and teaching demo. Not a medical device, not for diagnosis.

## What it does

- **Three scores side by side.** TPS (tumour cells only), CPS (tumour plus immune cells) and a stand-in for the SP142 immune-cell area, each checked against published cut-offs.
- **Corrections.** Click a cell, or use the keyboard, to change its type or its staining.
- **Counting.** Count ten cells at a time in one spot, in five spots or scattered, with a 95% interval that grows and shrinks beside the cut-off.
- **A small cell detector** that runs inside the browser on a brown-stain image. The picture is not uploaded. Its weights are not in this repository, so the online demo has no detector.
- **Measured results**, on real public tissue images, with sample sizes.

## What we found

- **One tissue field, two answers.** In a bowel field with 6,396 tumour cells, TPS is 0.02% and CPS is 2.8: negative at TPS 1%, positive at CPS 1. Six expert-labelled fluorescence fields were scored; they show how scores split, not how often.
- **Counting in one spot misleads.** On lung cancer regions with a mixed pattern (TPS 5 to 95%, 31 regions, 14 patients), the 95% interval from 100 neighbouring tumour cells held the region's real TPS 26% of the time. With 100 scattered cells it was 96%. Over all 71 regions that had both stained and unstained cells, one spot reached 59%.
- **100 cells cannot rule out 1%.** With no stained cell among 100, the 95% interval still reaches 3.7%. It takes 381 such cells to get below 1%.
- **Trained readers disagree.** In 6 of 21 patients the three readers did not all choose the same TPS category (below 1%, 1 to 49%, 50% and above).
- **The detector is behind a person.** On those 21 patients, unseen in training, its mean F1 against readers is 0.61 (95% interval 0.56 to 0.65). Readers against each other reach 0.69, and the dataset authors' own model 0.60. Its TPS category matched the middle reader in 17 of 21 patients.
- **A borrowed stain threshold is risky.** A brightness threshold set on two fields and used on a third moved CPS from 6.8 to 39.7 in one case and from 2.8 to 0.4 in another.

All numbers come from files in `results/`, made by the scripts in `scripts/`.

## Try it

```sh
cd web && python3 -m http.server 8000      # then open http://localhost:8000
```

The web app is plain HTML, CSS and JavaScript. Nothing to build or install.

```sh
pip install -e ".[dev]"
python3 -m pytest                          # Python tests
pdl1score cells.csv                        # score a table with columns type, pdl1 and, if known, area
(cd tests/web && npm install && npm test)  # JavaScript tests
```

Rebuild the numbers from the public data with `pip install -e ".[experiments]"` and `sh scripts/run_all.sh` (about 4 GB of downloads, about 45 minutes on 4 cores).

## Folders

| Folder | What is in it |
|---|---|
| `src/pdl1score/` | The Python package: scores, cut-offs, intervals, counting plans, agreement, detector |
| `scripts/` | Data download and one script per experiment |
| `results/` | The measured numbers as JSON |
| `web/` | The demo site, ready for Vercel |
| `tests/` | Python tests, and JavaScript tests in `tests/web/` |
| `docs/` | `lesson.md` to learn from, `sources.md` with links |
| `data/` | Where downloads go. Not committed |

## Data and licences

The demo shows images from two public datasets, one of them for non-commercial use only. Read `DATA_LICENSES.md` before you publish or reuse anything.

## Limits

- TPS was measured on selected regions, not on whole slides.
- CPS rests on six fluorescence fields from two tissues. No brown-stain images with expert immune-cell calls were found, so CPS on brown stain is not validated.
- The detector sorts cells into stained tumour, unstained tumour and the rest. It does not find immune cells.
- The IC score divides by the area of all outlined cells, not by the true tumour area.

## What is not in this repository

Three brown-stain cases and the cell detector's weights are left out, because their data (IGNITE, CC BY-NC-SA 4.0)
may only be used non-commercially. The scripts rebuild them from the source; see [DATA_LICENSES.md](DATA_LICENSES.md).

## Part of a series

One of eight research demos on digital scores in cancer pathology. All of them are on [one page](https://digital-pathology-score.vercel.app).
