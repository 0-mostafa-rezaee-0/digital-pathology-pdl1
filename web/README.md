# web

The demo site. Static files, no build step. Serve this folder: `python3 -m http.server`.

| File | Job |
|---|---|
| `index.html`, `style.css`, `app.mjs` | The page and its wiring |
| `viewer.mjs` | Canvas: picture, cell marks, zoom |
| `scoring.mjs`, `stats.mjs` | Scores, intervals and counting plans, twin of the Python code |
| `detector.mjs`, `detector-worker.mjs` | The neural network in plain JavaScript |
| `synthetic.mjs` | Computer-made cases |
| `table.mjs` | Cell tables in and out |
| `charts.mjs` | SVG charts |
| `vercel.json` | Headers for Vercel |
| `data/` | Built by `scripts/prepare_web.py`. `scripts/export_detector.py` builds the detector weights, which are not included |

`build-public.mjs` makes the copy that goes online, in `dist/`. It leaves out the non-commercial images and detector.
