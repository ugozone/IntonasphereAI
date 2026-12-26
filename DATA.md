# Data for the LSA 2027 study

**Prepared by:** Jamike Ugochukwu Okoroji, PhD Candidate (ABD), Department of Modern Languages and Classics, Barefield College of Arts and Sciences, The University of Alabama, Tuscaloosa, Alabama, USA.

**Status: not yet deposited.** The PFC recordings belong to the PFC project. Permission to share the material below has been requested from the PFC team; nothing will be uploaded before they agree, and this page will then give the dataset's DOI.

This repository holds code only. It contains no PFC audio, TextGrids or corpus metadata, and `.gitignore` keeps WAV, TextGrid, CSV and Excel files out of it.

## What would be deposited

Two records on Zenodo, linked to the software record ([10.5281/zenodo.23290623](https://doi.org/10.5281/zenodo.23290623)):

| Record | Contents | Access |
| --- | --- | --- |
| Annotations | The TextGrid each of the 234 tokens was measured on (WebMAUS or corrected by hand), the cue TextGrids written by IntonaSphere AI, the F_ToBI proposal TextGrids, the 48-token validation sample, and per token the final-syllable start and end, F0 at start and end and the contour label, by the tool and by hand | Open, or restricted if the PFC team prefers |
| Sentence clips | The four analysed sentences of the *texte lu*, cut from the recordings (not the full recordings), one WAV per token | Restricted: on request only |

The hand-measurement notes (transcriptions and remarks on individual speakers) are not included.

## Licence and citation

Creative Commons Attribution-NonCommercial 4.0 International ([CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)), for non-commercial research and teaching only, under the PFC project's conditions. Any use must cite the project (https://www.projet-pfc.net) and:

> Durand, J., Laks, B., & Lyche, C. (2002). La phonologie du français contemporain: usages, variétés et structure. In C. Pusch & W. Raible (Eds.), *Romanistische Korpuslinguistik: Korpora und gesprochene Sprache / Romance Corpus Linguistics: Corpora and Spoken Language* (pp. 93–106). Tübingen: Gunter Narr.

## How the folders are built

`modules.data_deposit` builds both records on your own computer from a run; it uploads nothing:

```bash
cd pipeline
python3 -m modules.data_deposit --results ~/Desktop/pfc_results --audio ~/Desktop/pfc_all \
    --hand ~/Desktop/pfc_results/validation_hand/validation_hand.csv \
    --sample ~/Desktop/pfc_results/validation_sample_seed2027.csv --out ~/Desktop/pfc_deposit
```

Each record gets a README, a licence notice, a `MANIFEST.csv` with the SHA-256 of every file, and a `zenodo_metadata.json`. See [`pipeline/README.md`](pipeline/README.md), "Preparing a data deposit".
