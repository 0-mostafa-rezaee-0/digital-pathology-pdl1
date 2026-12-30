# Deploy to Vercel

Deployed at https://digital-pathology-pdl1.vercel.app. The site is static, so these steps are all there is.

1. In Vercel choose **Add New, Project** and import the repository.
2. Set **Root Directory** to `web`.
3. Set **Framework Preset** to **Other**. `web/vercel.json` sets the build and output folders.
4. Press **Deploy**.

After it is up, check:

- The first case shows TPS 0.8% and CPS 6.8.
- On case "Lung, brown stain E" the button **Let the detector try this picture** finishes and opens a new case.
- **What we measured** shows its charts.

`web/vercel.json` sets the security headers. The page loads nothing from other sites and needs no keys.

Before making the site public, read `DATA_LICENSES.md`: three images and the detector are for non-commercial use only.

The online copy has four cases and no detector: the other three cases and the detector are for non-commercial use only.
