# Data licences

The IGNITE cases and the detector weights in the table below are **not included** in this repository.

| What | Where in this folder | From | Licence |
|---|---|---|---|
| Four fluorescence fields and their cell tables | `web/data/panm/` | Pan-Multiplex (Pan-M), Rumberger and colleagues, [main dataset](https://huggingface.co/datasets/JLrumberger/Pan-Multiplex) and [gold standard images](https://huggingface.co/datasets/JLrumberger/Pan-Multiplex-Gold-Standard) | CC BY-SA 4.0 |
| Three brown-stain regions and their cell tables | `web/data/ignite/` | IGNITE data toolkit, van Eekelen, Spronck and colleagues, [Zenodo 17735903](https://zenodo.org/records/17735903) | CC BY-NC-SA 4.0 |
| Detector weights | `web/model/` | Trained here on IGNITE images | Treat as CC BY-NC-SA 4.0, because of the training data |

What was changed: for Pan-M, three channels (PD-L1, keratin, nuclei) were brightness-scaled, joined into one picture and halved in size, and the expert labels were reduced to type and staining. For IGNITE, images were saved as JPEG and the labels reduced to positions and classes.

**The licence of the gold standard images is stated on one page only.** The page that holds the images names no licence. The main dataset page, by the same authors, carries CC BY-SA 4.0 and describes these labels as part of the dataset. If you want certainty before a public launch, ask the authors.

**Non-commercial means non-commercial.** To use the app in a setting that might be commercial, delete `web/data/ignite/` and `web/model/`, remove the three `patient...` entries from `web/data/cases.json`, and hide the two detector buttons in `web/index.html`. The rest keeps working.

No patient names or dates are in any of these files. Case names such as `patient120` are the numbers the dataset authors gave.

The code has no licence yet. That is for the owner of the repository to choose.
