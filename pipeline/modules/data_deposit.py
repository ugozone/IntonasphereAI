"""
IntonaSphere AI - prepare a data deposit (e.g. for Zenodo) from a run
=====================================================================

    python -m modules.data_deposit --results ~/Desktop/pfc_results --audio ~/Desktop/pfc_all \
        --hand ~/Desktop/pfc_results/validation_hand/validation_hand.csv \
        --sample ~/Desktop/pfc_results/validation_sample_seed2027.csv --out ~/Desktop/pfc_deposit

Builds, on your own computer, the folders to upload as a dataset next to the software
record, so that other researchers can redo the analysis. Nothing is uploaded or sent:
check the folders, get the corpus owners' permission, then upload them yourself.

    <out>/open/      record 1, open access (or restricted, as the corpus owners prefer)
        textgrids/alignment/   the TextGrid each token was measured on (WebMAUS or yours,
                               see ALIGNMENT_SOURCE in MANIFEST.csv)
        textgrids/cues/        the cue TextGrids the tool wrote (final syllable, onset, peak,
                               valley, offset)
        textgrids/ftobi/       the F_ToBI proposal TextGrids (French only)
        validation/validation_sample.csv    the tokens drawn for the hand check
        validation/validation_measures.csv  per token: final-syllable start and end, F0 at
                               start and end, contour label; by the tool and by hand.
                               The hand NOTE column is left out on purpose.
        README.md, LICENSE.txt, MANIFEST.csv (sha256 of every file), zenodo_metadata.json
    <out>/audio/     record 2, the sentence clips the tool analysed (the WAV files listed
                     in the results, not full recordings); meant as RESTRICTED access
        audio/*.wav, README.md, LICENSE.txt, MANIFEST.csv, zenodo_metadata.json

Licence: CC BY-NC 4.0 by default (--license), with the corpus citation you give
(--corpus-citation). The corpus owners' conditions come first: --access open|restricted.
"""
from __future__ import annotations

from . import user_path, CSV_ENCODING

import argparse
import hashlib
import json
import shutil
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from .compare_runs import load as load_results
from .validate_hand import load_hand, compare
from .i18n import t as tr, add_lang_option

SOFTWARE_DOI = "10.5281/zenodo.23290623"
AUTHOR_ROLE = "PhD Candidate (ABD)"
AFFILIATION = ("Department of Modern Languages and Classics, Barefield College of Arts and Sciences, "
               "The University of Alabama")
DEFAULT_CORPUS = ("Durand, J., Laks, B., & Lyche, C. (2002). La phonologie du français contemporain: "
                  "usages, variétés et structure. In C. Pusch & W. Raible (Eds.), Romanistische "
                  "Korpuslinguistik: Korpora und gesprochene Sprache / Romance Corpus Linguistics: "
                  "Corpora and Spoken Language (pp. 93-106). Tübingen: Gunter Narr. "
                  "Project PFC: https://www.projet-pfc.net")
LICENSES = {"cc-by-nc-4.0": ("Creative Commons Attribution-NonCommercial 4.0 International",
                             "https://creativecommons.org/licenses/by-nc/4.0/"),
            "cc-by-4.0": ("Creative Commons Attribution 4.0 International",
                          "https://creativecommons.org/licenses/by/4.0/")}
MEASURE_COLS = ["TOKEN_ID", "SENTENCE_ID", "SYLL_START_S", "FINAL_SYLLABLE_START", "SYLL_END_S",
                "FINAL_SYLLABLE_END", "F0_START_HZ", "F0_ONSET_HZ", "F0_END_HZ", "F0_OFFSET_HZ",
                "CONTOUR_HAND", "CONTOUR_TOOL"]
MEASURE_NAMES = {"SYLL_START_S": "START_S_HAND", "FINAL_SYLLABLE_START": "START_S_TOOL",
                 "SYLL_END_S": "END_S_HAND", "FINAL_SYLLABLE_END": "END_S_TOOL",
                 "F0_START_HZ": "F0_START_HZ_HAND", "F0_ONSET_HZ": "F0_START_HZ_TOOL",
                 "F0_END_HZ": "F0_END_HZ_HAND", "F0_OFFSET_HZ": "F0_END_HZ_TOOL"}


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _find(name, results: Path, extra: List[Path]) -> Optional[Path]:
    """A file named in the results: as written (absolute or relative), else by its name in the
    results folder, its aligned/, final_domain/ or ftobi/ subfolder, or the extra folders."""
    if not isinstance(name, str) or not name.strip():
        return None
    p = Path(name).expanduser()
    for cand in ([p] if p.is_absolute() else [Path.cwd() / p, results / p]):
        if cand.is_file():
            return cand
    for d in [results, results / "aligned", results / "final_domain", results / "ftobi", *extra]:
        if d and (d / p.name).is_file():
            return d / p.name
    return None


def _write_common(folder: Path, files: List[Dict], title: str, description: str, keywords: List[str],
                  license_id: str, access: str, creator: str, affiliation: str, corpus: str,
                  readme_body: str) -> None:
    lic_name, lic_url = LICENSES[license_id]
    for r in files:
        p = folder / r["PATH"]
        r["BYTES"] = p.stat().st_size
        r["SHA256"] = _sha256(p)
    pd.DataFrame(files, columns=["PATH", "KIND", "TOKEN_ID", "SOURCE", "BYTES", "SHA256"]).to_csv(
        folder / "MANIFEST.csv", index=False, encoding=CSV_ENCODING)
    (folder / "LICENSE.txt").write_text(
        f"{lic_name} ({license_id.upper()})\n{lic_url}\n\n"
        f"Corpus data remain the property of their owners and are shared with their permission, for\n"
        f"non-commercial research and teaching only. Any use must cite the corpus:\n{corpus}\n\n"
        f"and the software that produced the annotations:\nOkoroji, J. U. IntonaSphere AI. "
        f"https://doi.org/{SOFTWARE_DOI}\n", encoding="utf-8")
    meta = {"metadata": {
        "upload_type": "dataset", "title": title, "description": description,
        "creators": [{"name": creator, "affiliation": affiliation}],
        "access_right": access, "license": license_id, "keywords": keywords,
        "publication_date": date.today().isoformat(),
        "related_identifiers": [{"identifier": SOFTWARE_DOI, "relation": "isSupplementTo", "scheme": "doi"}],
        "notes": "Shared with the permission of the corpus owners. Corpus citation: " + corpus}}
    if access == "restricted":
        meta["metadata"]["access_conditions"] = ("Access on request, for non-commercial research and teaching, "
                                                 "under the corpus owners' conditions.")
    (folder / "zenodo_metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (folder / "README.md").write_text(
        f"# {title}\n\nPrepared by {creator.split(', ')[1] + ' ' + creator.split(', ')[0] if ', ' in creator else creator}, "
        f"{AUTHOR_ROLE}, {affiliation}.\n\n{description}\n\n{readme_body}\n\n"
        f"## Licence and citation\n\n{lic_name} ({lic_url}). Non-commercial research and teaching only, "
        f"under the corpus owners' conditions. Cite the corpus:\n\n> {corpus}\n\nand the software:\n\n"
        f"> Okoroji, J. U. IntonaSphere AI. https://doi.org/{SOFTWARE_DOI}\n\n"
        f"`MANIFEST.csv` lists every file with its size and SHA-256.\n", encoding="utf-8")


def run(results: Path, audio: Optional[Path], out: Path, hand: Optional[Path] = None,
        sample: Optional[Path] = None, license_id: str = "cc-by-nc-4.0", access_open: str = "open",
        access_audio: str = "restricted", creator: str = "Okoroji, Jamike Ugochukwu",
        affiliation: str = AFFILIATION, corpus: str = DEFAULT_CORPUS,
        corpus_name: str = "PFC (Phonologie du Français Contemporain), texte lu",
        with_audio: bool = True, quiet: bool = False) -> Dict[str, int]:
    if license_id not in LICENSES:
        raise SystemExit(tr('Unknown licence {lic}: use one of {choices}', lic=license_id, choices=", ".join(LICENSES)))
    if out.exists() and any(out.iterdir()):
        raise SystemExit(tr('{out} is not empty: choose a new, empty folder', out=out))
    df = load_results(results)
    o_dir, a_dir = out / "open", out / "audio"
    o_files: List[Dict] = []
    a_files: List[Dict] = []
    missing: List[str] = []

    def add(src: Optional[Path], base: Path, sub: str, kind: str, token: str, source: str, rows: List[Dict], label: str):
        if src is None:
            missing.append(f"{token}: {label}")
            return
        d = base / sub
        d.mkdir(parents=True, exist_ok=True)
        dest = d / src.name
        if not dest.exists():
            shutil.copy2(src, dest)
            rows.append({"PATH": f"{sub}/{src.name}", "KIND": kind, "TOKEN_ID": token, "SOURCE": source})

    for _, r in df.iterrows():
        tok = str(r.get("TOKEN_ID", ""))
        extra = [audio] if audio else []
        tg = r.get("TEXTGRID_USED")
        if isinstance(tg, str) and tg.strip():
            add(_find(tg, results, extra), o_dir, "textgrids/alignment", "alignment TextGrid", tok,
                str(r.get("ALIGNMENT_SOURCE", "")), o_files, "alignment TextGrid")
        if isinstance(r.get("CUES_TEXTGRID"), str) and r.get("CUES_TEXTGRID"):
            add(_find(r["CUES_TEXTGRID"], results, []), o_dir, "textgrids/cues", "cue TextGrid", tok,
                "IntonaSphere AI", o_files, "cue TextGrid")
        if isinstance(r.get("FTOBI_TEXTGRID"), str) and r.get("FTOBI_TEXTGRID"):
            add(_find(r["FTOBI_TEXTGRID"], results, []), o_dir, "textgrids/ftobi", "F_ToBI proposal TextGrid", tok,
                "IntonaSphere AI", o_files, "F_ToBI TextGrid")
        if with_audio and isinstance(r.get("AUDIO_FILE"), str) and r.get("AUDIO_FILE"):
            add(_find(r["AUDIO_FILE"], results, extra), a_dir, "audio", "sentence clip (WAV)", tok,
                corpus_name, a_files, "sound file")

    n_val = 0
    if sample:
        d = o_dir / "validation"
        d.mkdir(parents=True, exist_ok=True)
        s = pd.read_csv(sample, encoding=CSV_ENCODING)
        s.to_csv(d / "validation_sample.csv", index=False, encoding=CSV_ENCODING)
        o_files.append({"PATH": "validation/validation_sample.csv", "KIND": "validation sample", "TOKEN_ID": "",
                        "SOURCE": "random draw"})
    if hand:
        d = o_dir / "validation"
        d.mkdir(parents=True, exist_ok=True)
        cmp_ = compare(load_hand(hand), df)
        m = cmp_[[c for c in MEASURE_COLS if c in cmp_.columns]].copy()
        for c in ("SYLL_START_S", "FINAL_SYLLABLE_START", "SYLL_END_S", "FINAL_SYLLABLE_END"):
            if c in m:
                m[c] = pd.to_numeric(m[c], errors="coerce").round(4)
        for c in ("F0_START_HZ", "F0_ONSET_HZ", "F0_END_HZ", "F0_OFFSET_HZ"):
            if c in m:
                m[c] = pd.to_numeric(m[c], errors="coerce").round(1)
        m = m.rename(columns=MEASURE_NAMES)
        m.to_csv(d / "validation_measures.csv", index=False, encoding=CSV_ENCODING)
        n_val = len(m)
        o_files.append({"PATH": "validation/validation_measures.csv", "KIND": "validation measures (tool and hand)",
                        "TOKEN_ID": "", "SOURCE": "hand measurement in Praat; IntonaSphere AI"})

    n_tok = len(df)
    desc_open = (f"Annotations produced by IntonaSphere AI for {n_tok} recordings of the {corpus_name}: the TextGrid "
                 f"each token was measured on, the cue TextGrids (final syllable, F0 onset, peak, valley, offset) and, "
                 f"for French, the F_ToBI proposal TextGrids"
                 + (f"; with the {n_val}-token validation sample measured by hand and the tool's values for the same "
                    f"tokens" if n_val else "") + ". No audio: the sentence clips are a separate record.")
    body_open = ("## Contents\n\n| Folder | What it holds |\n| --- | --- |\n"
                 "| `textgrids/alignment/` | The TextGrid each token was measured on. `MANIFEST.csv` says whether it came "
                 "from WebMAUS or was corrected by hand (column SOURCE). |\n"
                 "| `textgrids/cues/` | The cues the tool measured, as TextGrid points and intervals. |\n"
                 "| `textgrids/ftobi/` | F_ToBI proposals (French only), to be checked by an annotator. |\n"
                 "| `validation/` | The validation sample and, per token, the final-syllable start and end, F0 at start "
                 "and end and the contour label, by hand (suffix _HAND) and by the tool (suffix _TOOL). |\n\n"
                 "Open a TextGrid with its sound (the audio record) in Praat to check any value.")
    _write_common(o_dir, o_files, f"IntonaSphere AI annotations: {corpus_name}", desc_open,
                  ["intonation", "prosody", "French", "PFC", "Praat", "TextGrid", "IntonaSphere AI"],
                  license_id, access_open, creator, affiliation, corpus, body_open)
    if with_audio and a_files:
        desc_audio = (f"The {len(a_files)} sentence clips analysed with IntonaSphere AI, cut from the {corpus_name}. "
                      f"Only the analysed sentences, not the full recordings.")
        body_audio = ("## Contents\n\n`audio/` holds one WAV per analysed sentence, named as in the annotation record "
                      "(e.g. 64aab1tw1.wav = speaker 64aab1, sentence 1). Pair each with its TextGrids from the "
                      "annotation record.")
        _write_common(a_dir, a_files, f"Sentence clips: {corpus_name} (IntonaSphere AI study)", desc_audio,
                      ["intonation", "prosody", "French", "PFC", "audio"], license_id, access_audio, creator,
                      affiliation, corpus, body_audio)
    if missing:
        (out / "missing_files.txt").write_text("\n".join(missing) + "\n", encoding="utf-8")
    counts = {"tokens": n_tok, "open_files": len(o_files), "audio_files": len(a_files), "validation_rows": n_val,
              "missing": len(missing)}
    if not quiet:
        print(tr('Deposit folders in {out}: {open_files} annotation file(s), {audio_files} sound file(s), {validation_rows} validation row(s), {missing} missing (see missing_files.txt)', out=out, **{k: v for k, v in counts.items() if k != 'tokens'}))
        print(tr('Nothing was uploaded. Check the folders, get the corpus owners\' permission, then upload each folder as its own record.'))
    return counts


def main():
    ap = argparse.ArgumentParser(description=tr('Prepare data-deposit folders (annotations, validation, sentence clips) from a run'))
    add_lang_option(ap)
    ap.add_argument("--results", required=True, help=tr('run_all output folder (intonasphere_results.xlsx or .csv)'))
    ap.add_argument("--audio", help=tr('folder with the WAV files that were analysed'))
    ap.add_argument("--out", required=True, help=tr('new, empty folder for the deposit'))
    ap.add_argument("--hand", help=tr('hand-measurement CSV (one row per token)'))
    ap.add_argument("--sample", help=tr('validation sample CSV'))
    ap.add_argument("--license", default="cc-by-nc-4.0", choices=sorted(LICENSES), help=tr('licence (default cc-by-nc-4.0)'))
    ap.add_argument("--access", default="open", choices=["open", "restricted"], help=tr('access for the annotation record (default open)'))
    ap.add_argument("--audio-access", default="restricted", choices=["open", "restricted"], help=tr('access for the sound record (default restricted)'))
    ap.add_argument("--no-audio", action="store_true", help=tr('leave the sound files out'))
    ap.add_argument("--corpus-citation", default=DEFAULT_CORPUS, help=tr('corpus citation written into the README and licence'))
    a = ap.parse_args()
    run(user_path(a.results), user_path(a.audio), user_path(a.out), user_path(a.hand), user_path(a.sample),
        a.license, a.access, a.audio_access, corpus=a.corpus_citation, with_audio=not a.no_audio)


if __name__ == "__main__":
    main()
