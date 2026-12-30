# Sources

Read on 29 and 30 December 2026. Each line says what the source supports. The short name in code style is the key used in `src/pdl1score/cutoffs.py`. "Abstract" or "summary" means that only that part was read.

## Scoring rules and cut-offs

- `agilent-ifu` [PD-L1 IHC 22C3 pharmDx, instructions for use, US (P03951, revision 23)](https://www.agilent.com/cs/library/packageinsert/public/P03951E_23.pdf). Table 1: lung cancer at TPS 1% (pembrolizumab) and 50% (cemiplimab), cervical and head and neck cancer at CPS 1, triple-negative breast cancer and oesophageal squamous cancer at CPS 10. The FDA list below shows changes made in 2026, so this revision may not be the newest.
- [22C3 pharmDx lung cancer interpretation manual](https://www.agilent.com/cs/library/usermanuals/public/29435-d66799-pd-l1-ihc22c3-nsclc-int-man-en.pdf). TPS definition and formula (page 24), any partial or complete membrane staining counts, cytoplasm and immune cells do not (page 24), at least 100 viable tumour cells (page 18), dividing an uneven tumour into sections (page 28).
- [22C3 pharmDx urothelial carcinoma interpretation manual, US](https://www.agilent.com/cs/library/usermanuals/public/29276_22C3_pharmdx_uc_interpretation_manual_us.pdf). CPS definition, formula and the cap at 100 (page 24), what the numerator takes in and leaves out (page 26), the 20x field rule for nearby immune cells (page 26), at least 100 viable tumour cells (page 18), cut-off CPS 10 (page 4), which US labels no longer ask for.
- `merck-2021` [Merck, 31 August 2021](https://www.merck.com/news/fda-approves-updated-indication-for-mercks-keytruda-pembrolizumab-for-treatment-of-certain-patients-with-urothelial-carcinoma-bladder-cancer). The US bladder cancer label of pembrolizumab dropped its PD-L1 condition, so CPS 10 is shown as no longer used.
- `agilent-gastric` [22C3 pharmDx gastric cancer interpretation manual, US](https://www.agilent.com:443/cs/library/usermanuals/public/29613-d0039853-22c3-pharmdx-gastric-interpretation-manual-us.pdf). CPS 1 as the cut-off (page 4), CPS reported as a whole number (page 73).
- `roche-sp142` [VENTANA PD-L1 (SP142) assay label and lung interpretation guide, FDA](https://www.accessdata.fda.gov/cdrh_docs/pdf16/P160002S012C.pdf). Tumour cell score, immune cell score as a share of the tumour area, what tumour area means, cut-off TC 50% or IC 10% in lung cancer, at least 50 viable tumour cells for this assay. It also lists IC 5% (urothelial) and IC 1% (triple-negative breast), which were later withdrawn.
- `genentech-2021` [Genentech, 27 August 2021](https://gene.com/media/press-releases/14927/2021-08-27/genentech-provides-update-on-tecentriq-u). US breast cancer indication of atezolizumab withdrawn.
- `genentech-2022` [Genentech, 28 November 2022](https://gene.com/media/statements/ps_112822). US urothelial cancer indication of atezolizumab withdrawn.
- [FDA list of companion diagnostics](https://www.fda.gov/medical-devices/in-vitro-diagnostics/list-cleared-or-approved-companion-diagnostic-devices-in-vitro-and-imaging-tools). Shows that cut-offs still move: 22C3 at CPS 1 for ovarian cancer and for oesophageal or gastro-oesophageal junction cancer in February 2026, and 28-8 at CPS 1 in July 2026. Only part of the page was read.

## Why the score matters, and how shaky it is

- [KEYNOTE-024, National Cancer Institute summary](https://cancer.gov/types/lung/research/pembrolizumab-nsclc-keynote-024). 305 patients with PD-L1 on at least half of their tumour cells; median time without progression 10.3 months on pembrolizumab, 6.0 on chemotherapy.
- [Fernandez and others, Modern Pathology 2023](https://pmc.ncbi.nlm.nih.gov/articles/10198879). 14 pathologists, 108 stomach or junction cancers: overall agreement on CPS below 1 or not was about 31%, on 10 about 68%, on 20 about 83%.
- [Yale Pathology news on the same study and a second one](https://medicine.yale.edu/news-article/research-from-yale-pathology-highlights-the-challenges-of-interpreting-pd-l1-expression-with-cps-method). 12 pathologists and 100 samples; training did not improve agreement.
- [Small biopsies misclassify up to 35% of PD-L1 assessments, 2018, abstract](https://read.qxmd.com/read/30095468/small-biopsies-misclassify-up-to-35-of-pd-l1-assessments-in-advanced-lung-non-small-cell-lung-carcinomas). Simulated biopsies from digitised sections: up to 35% wrong for very small ones, 10% at 5 mm.
- [Thunnissen and others, Modern Pathology 2020](https://www.nature.com/articles/s41379-019-0383-9). Small tissue cores against whole sections in lung cancer: agreement is good, not perfect, and too-low scores are commoner than too-high ones. The authors suggest at least four biopsies.
- [PD-L1 heterogeneity in lung cancer, Journal of Thoracic Disease 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8339751). Two blocks of the same tumour fell in different TPS groups in 19 of 53 cases.

## Data

- [IGNITE data toolkit, Zenodo record 17735903](https://zenodo.org/records/17735903), version of 27 November 2025, licence CC BY-NC-SA 4.0. Brown-stain PD-L1 images of lung cancer with labelled cells, readings by several people, and the authors' model output.
- [The IGNITE paper, arXiv 2507.16855](https://arxiv.org/html/2507.16855v1). How the cells were labelled, the readers, 0.5 micrometres per pixel, the 10 and 4 micrometre matching distances, F1 between readers 0.70 and between readers and the authors' algorithm 0.61.
- [Pan-Multiplex (Pan-M) dataset, Hugging Face](https://huggingface.co/datasets/JLrumberger/Pan-Multiplex), licence CC BY-SA 4.0. The per-cell table with expert labels.
- [Pan-M gold standard images, Hugging Face](https://huggingface.co/datasets/JLrumberger/Pan-Multiplex-Gold-Standard). The images and cell outlines behind those labels, from the same authors. This page names no licence of its own; the main dataset page describes these labels as part of the CC BY-SA 4.0 dataset.
- [The Nimbus paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC11185540). How the expert labels were made and checked twice.

## Methods

- [Zou and Donner, Statistics in Medicine 2008, among the MOVER papers](https://publish.uwo.ca/~gzou2/10MOVERs.pdf). Joining two single confidence intervals into one for a sum or difference. We checked our use of it by simulation in `tests/test_intervals.py`.
