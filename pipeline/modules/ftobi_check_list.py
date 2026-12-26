"""
IntonaSphere AI - token list for the full hand correction of F_ToBI (praat/ftobi_full_check.praat)
===================================================================================================

Author:       Jamike Ugochukwu Okoroji
Status:       PhD student
Department:   Department of Modern Languages and Classics
University:   The University of Alabama
Dissertation: Prosodic Variation of Interrogatives in the French PFC Corpus (in progress)
Year:         2026

Writes ftobi_check_list.tsv in the results folder of a run: one row per token used for tune choice
(USE_FOR_TUNE = yes in the selection sheet), ordered Q1, Q2, Q3, S4 and then by site, with the
recording, the F_ToBI TextGrid proposed by the program, the program's nuclear configuration and
tones, the speaker's pitch range and the final syllable of the run.

    python -m modules.ftobi_check_list --out ~/Desktop/pfc_results --folder ~/Desktop/pfc_all

Then copy praat/ftobi_full_check.praat into the results folder, next to ftobi_check_list.tsv, open
it in Praat and press Run. The script corrects COPIES of the F_ToBI TextGrids in
<results>/ftobi_hand/ (tones, breaks, AP / ip / IP and the word, syllable and phone boundaries)
and logs each finished token in ftobi_hand/ftobi_full_log.csv. The pipeline never writes to
ftobi_hand/, so a new run cannot erase the corrections, and the original proposals are kept.
Paths in the list are relative to the results folder, as the Praat script expects.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd

LIST_COLUMNS = ["ORDER", "TOKEN_ID", "SENTENCE_ID", "SITE_ID", "SELECTION", "AUDIO", "FTOBI_TEXTGRID",
                "AUTO_NUCLEAR", "AUTO_TONES", "UNCERTAIN", "FLOOR", "CEILING",
                "SYLL_START", "SYLL_END", "SYLL_LABEL", "MEASURED"]
SENTENCE_ORDER = {"Q1": 1, "Q2": 2, "Q3": 3, "S4": 4}


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)


def build_list(out: Path, folder: Path) -> pd.DataFrame:
    """Rows for every token usable for tune choice, in checking order."""
    sel = _read(out / "intonasphere_selection.csv")
    ft = _read(out / "ftobi" / "ftobi_tokens.csv").set_index("TOKEN_ID")
    res = _read(out / "intonasphere_results.csv").set_index("TOKEN_ID")
    rows = []
    for _, s in sel[sel["USE_FOR_TUNE"] == "yes"].iterrows():
        tid = s["TOKEN_ID"]
        if tid not in ft.index:
            raise SystemExit(f"{tid}: no F_ToBI proposal in ftobi/ftobi_tokens.csv - run the pipeline first")
        f, r = ft.loc[tid], (res.loc[tid] if tid in res.index else pd.Series(dtype=str))
        audio = folder / f["AUDIO_FILE"]
        stem = Path(f["AUDIO_FILE"]).stem
        tg = out / "ftobi" / f"{stem}_ftobi.TextGrid"
        for p in (audio, tg):
            if not p.exists():
                raise SystemExit(f"{tid}: file not found: {p}")
        rows.append({
            "TOKEN_ID": tid, "SENTENCE_ID": s["SENTENCE_ID"], "SITE_ID": s["SITE_ID"],
            "SELECTION": s["SELECTION_DECISION"].replace("–", "-"),
            "AUDIO": os.path.relpath(audio, out), "FTOBI_TEXTGRID": os.path.relpath(tg, out),
            "AUTO_NUCLEAR": f.get("NUCLEAR", "") or "none", "AUTO_TONES": f.get("TONES", "") or "none",
            "UNCERTAIN": "yes" if f.get("NUCLEAR_UNCERTAIN", "") == "True" else "no",
            "FLOOR": r.get("PITCH_FLOOR_HZ", "") or "75", "CEILING": r.get("PITCH_CEILING_HZ", "") or "500",
            "SYLL_START": r.get("FINAL_SYLLABLE_START", ""), "SYLL_END": r.get("FINAL_SYLLABLE_END", ""),
            "SYLL_LABEL": (r.get("FINAL_SYLLABLE_LABEL", "") or "").replace("\t", " "),
            "MEASURED": s.get("USE_FOR_MEASURES", ""),
        })
    rows.sort(key=lambda x: (SENTENCE_ORDER.get(x["SENTENCE_ID"], 9), x["SITE_ID"], x["TOKEN_ID"]))
    df = pd.DataFrame(rows)
    df.insert(0, "ORDER", range(1, len(df) + 1))
    return df[LIST_COLUMNS]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Token list for praat/ftobi_full_check.praat")
    ap.add_argument("--out", required=True, help="results folder of the run (contains intonasphere_selection.csv)")
    ap.add_argument("--folder", required=True, help="folder with the token recordings (.wav)")
    a = ap.parse_args(argv)
    out = Path(os.path.expanduser(a.out)).resolve()
    folder = Path(os.path.expanduser(a.folder)).resolve()
    df = build_list(out, folder)
    dest = out / "ftobi_check_list.tsv"
    df.to_csv(dest, sep="\t", index=False, encoding="utf-8")
    counts = df["SENTENCE_ID"].value_counts().reindex(list(SENTENCE_ORDER)).fillna(0).astype(int)
    print(f"{len(df)} tokens ({', '.join(f'{k} {v}' for k, v in counts.items())}) -> {dest}")


if __name__ == "__main__":
    main()
