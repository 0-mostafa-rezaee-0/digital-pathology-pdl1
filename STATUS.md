# Status

Last updated: 29 December 2026 (US Eastern).

## Done

- Scores, cut-offs, intervals and counting plans in Python, with a JavaScript twin held to the same answers.
- Experiments on two public datasets of real tissue: score disagreement, counting, agreement between readers, automatic stain calls, and a small cell detector tested on 21 unseen patients.
- Web app with editing, counting, detector and results. Deployed at https://digital-pathology-pdl1.vercel.app.
- Lesson, sources, data licences.

## Not tested

- The page was run in a simulated browser (jsdom), which checks behaviour. Nobody has looked at its layout in a real one yet, on a desktop or a phone.
- CPS on brown stain. No public brown-stain images with expert immune-cell calls were found.
- Whole slides. Everything here was measured on selected regions.
- The detector on scanners, labs or antibodies outside the two centres in its data.

## Waiting for the owner

- Review and merge of the pull request.
- Deployment, see `DEPLOY.md`.
- A licence for the code, and a look at `DATA_LICENSES.md` before anything goes public.

## Good next steps

1. Intervals that respect clustering, by resampling tiles instead of cells, checked against the coverage numbers in `results/counting.json`.
2. Brown-stain images with labelled immune cells, to test CPS where it is used.
3. A detector class for immune cells, trained on such images.
