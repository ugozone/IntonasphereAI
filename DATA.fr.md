# Données de l'étude LSA 2027

**Préparé par :** Jamike Ugochukwu Okoroji, doctorant (ABD), Department of Modern Languages and Classics, Barefield College of Arts and Sciences, The University of Alabama, Tuscaloosa, Alabama, États-Unis.

**Statut : pas encore déposées.** Les enregistrements PFC appartiennent au projet PFC. L'autorisation de partager le matériel ci-dessous a été demandée à l'équipe PFC ; rien ne sera déposé avant son accord, et cette page donnera alors le DOI du jeu de données.

Ce dépôt ne contient que du code. Il ne contient ni son, ni TextGrid, ni métadonnées PFC, et `.gitignore` en écarte les fichiers WAV, TextGrid, CSV et Excel.

## Ce qui serait déposé

Deux enregistrements sur Zenodo, liés à celui du logiciel ([10.5281/zenodo.23290623](https://doi.org/10.5281/zenodo.23290623)) :

| Enregistrement | Contenu | Accès |
| --- | --- | --- |
| Annotations | Le TextGrid sur lequel chacun des 234 énoncés a été mesuré (WebMAUS ou corrigé à la main), les TextGrids d'indices écrits par IntonaSphere AI, les TextGrids de propositions F_ToBI, l'échantillon de validation de 48 énoncés et, pour chacun, le début et la fin de la syllabe finale, la F0 au début et à la fin et l'étiquette de contour, par l'outil et à la main | Ouvert, ou restreint si l'équipe PFC le préfère |
| Extraits de phrases | Les quatre phrases analysées du texte lu, découpées dans les enregistrements (et non les enregistrements complets), un WAV par énoncé | Restreint : sur demande seulement |

Les notes des mesures manuelles (transcriptions et remarques sur des locuteurs) ne sont pas incluses.

## Licence et citation

Creative Commons Attribution - Pas d'utilisation commerciale 4.0 International ([CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.fr)), pour la recherche et l'enseignement non commerciaux, aux conditions du projet PFC. Toute utilisation doit citer le projet (https://www.projet-pfc.net) et :

> Durand, J., Laks, B., & Lyche, C. (2002). La phonologie du français contemporain : usages, variétés et structure. In C. Pusch & W. Raible (dir.), *Romanistische Korpuslinguistik: Korpora und gesprochene Sprache / Romance Corpus Linguistics: Corpora and Spoken Language* (p. 93–106). Tübingen : Gunter Narr.

## Comment les dossiers sont construits

`modules.data_deposit` construit les deux enregistrements sur votre ordinateur à partir d'un run ; il n'envoie rien :

```bash
cd pipeline
python3 -m modules.data_deposit --results ~/Desktop/pfc_results --audio ~/Desktop/pfc_all \
    --hand ~/Desktop/pfc_results/validation_hand/validation_hand.csv \
    --sample ~/Desktop/pfc_results/validation_sample_seed2027.csv --out ~/Desktop/pfc_deposit
```

Chaque enregistrement reçoit un README, une notice de licence, un `MANIFEST.csv` avec le SHA-256 de chaque fichier et un `zenodo_metadata.json`. Voir [`pipeline/README.fr.md`](pipeline/README.fr.md), « Préparer un dépôt de données ».
