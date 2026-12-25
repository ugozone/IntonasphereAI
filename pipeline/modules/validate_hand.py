"""
IntonaSphere AI - agreement between the tool and hand measurements (validation sample)
=====================================================================================

    python -m modules.validate_hand --results ~/Desktop/pfc_results \
        --hand ~/Desktop/pfc_results/validation_hand/validation_hand.csv

A sample of tokens is measured by hand in Praat, blind to the tool's values, and saved
as one CSV row per token. This command matches each hand row to the tool's row with the
same TOKEN_ID (e.g. 64aab1tw_Q1) in intonasphere_results.xlsx / .csv and reports how far
the two agree. These are the validation figures for a paper or a talk.

Hand CSV: the columns written by praat/validation_hand_measurements.praat (French: _fr.praat)
    TOKEN_ID, SYLL_START_S, SYLL_END_S, F0_START_HZ, F0_END_HZ, CONTOUR_HAND   (required)
    SENTENCE_ID, PITCH_FLOOR_HZ, NOTE                                          (optional)
CONTOUR_HAND is one of fall, rise, plateau, rise-fall, fall-rise. An F0 of 0 or a blank
means no measurable F0 by hand: the token stays in the boundary and contour measures and
is left out of the F0 measures. A NOTE that starts "ear: X; track: Y; ..." gives the ear's
label and the annotator's reading of the pitch track; both are compared too.

Measures (absolute hand - tool differences; reference = hand)
-------------------------------------------------------------
boundaries  final-syllable start and end: median |difference| in ms, share within
            20 ms and 50 ms (--ms)
F0          at the syllable start (tool F0_ONSET_HZ) and end (tool F0_OFFSET_HZ):
            median |difference| in semitones, share within 1 and 2 ST (--st)
contour     agreement and Cohen's kappa with 5 classes and with 3 (rise-fall -> fall,
            fall-rise -> rise), and the confusion table
ear/track   agreement between the ear's label and the track's label in the notes
All of these for the whole sample and for each sentence (SENTENCE_ID).

Checks (sheet CHECKS): entries worth a second look before the figures are reported.
They only flag; nothing in the hand CSV is changed.
    CHECK  LABEL_VS_NOTE    saved contour label differs from the note's "ear:" label
    CHECK  F0_START_GAP     hand and tool F0 more than --f0-flag ST apart (default 3):
    CHECK  F0_END_GAP       a typo, an octave error or a different measuring point
    CHECK  NOT_IN_RESULTS   no tool row with this TOKEN_ID
    CHECK  NO_SYLLABLE      no final syllable marked
    CHECK  NO_CONTOUR       contour label missing or not one of the five classes
    INFO   NO_F0            no measurable F0 by hand (left out of the F0 measures)
    INFO   F0_AT_FLOOR      hand F0 within 2 Hz of the speaker's pitch floor (creak?)

Output (in --out, by default the folder of the hand CSV):
    validation_hand_compare.xlsx   SUMMARY, CONFUSION_5, CONFUSION_3, TOKENS, CHECKS
    validation_hand_compare.csv    one row per token (same as the TOKENS sheet)
    validation_hand_report.txt     the figures and the checks, in English or French
To re-check a flagged token in Praat: praat/open_validation_token.praat (French: _fr.praat).
"""
from __future__ import annotations

from . import user_path, CSV_ENCODING

import argparse
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .compare_runs import load as load_results
from .validate_ftobi import kappa
from .i18n import t as tr, add_lang_option

CLASSES = ["fall", "rise", "plateau", "rise-fall", "fall-rise"]
TO_3 = {"fall": "fall", "rise-fall": "fall", "rise": "rise", "fall-rise": "rise", "plateau": "plateau"}
HAND_REQUIRED = ["TOKEN_ID", "SYLL_START_S", "SYLL_END_S", "F0_START_HZ", "F0_END_HZ", "CONTOUR_HAND"]
TOOL_REQUIRED = ["TOKEN_ID", "FINAL_SYLLABLE_START", "FINAL_SYLLABLE_END", "F0_ONSET_HZ", "F0_OFFSET_HZ", "CONTOUR_CLASS"]


# ---------------------------------------------------------------------------
def load_hand(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise SystemExit(tr('Hand CSV not found: {path}', path=path))
    df = pd.read_csv(path, encoding=CSV_ENCODING, dtype={"TOKEN_ID": str})
    df.columns = [str(c).strip() for c in df.columns]
    missing = [c for c in HAND_REQUIRED if c not in df.columns]
    if missing:
        raise SystemExit(tr('The hand CSV has no column {cols}', cols=", ".join(missing)))
    for c in ("TOKEN_ID", "CONTOUR_HAND", "SENTENCE_ID", "NOTE"):
        if c in df.columns:
            df[c] = df[c].astype("string").str.strip()
    df["CONTOUR_HAND"] = df["CONTOUR_HAND"].str.lower()
    return df


def note_label(note, key: str) -> Optional[str]:
    """Contour class named after 'ear:' or 'track:' in a note, up to the next ';'.
    'ear: fall (creaky); track: shallow fall, then flat; ...' -> 'fall' for both keys.
    None if the key is absent or names no class ('ear: unsure', 'track: none')."""
    if not isinstance(note, str):
        return None
    m = re.search(r"(?:^|;)\s*" + key + r"\s*:([^;]*)", note, flags=re.I)
    if not m:
        return None
    text = re.sub(r"\([^)]*\)", " ", m.group(1)).lower()
    found = [(text.find(c), -len(c), c) for c in CLASSES if re.search(r"(?<![a-z-])" + c + r"(?![a-z-])", text)]
    return min(found)[2] if found else None


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def compare(hand: pd.DataFrame, tool: pd.DataFrame) -> pd.DataFrame:
    """One row per hand token, with the tool's values and the hand - tool differences."""
    missing = [c for c in TOOL_REQUIRED if c not in tool.columns]
    if missing:
        raise SystemExit(tr('The results have no column {cols}', cols=", ".join(missing)))
    keep = TOOL_REQUIRED + [c for c in ("SENTENCE_ID",) if c in tool.columns]
    t = tool[keep].copy()
    t["TOKEN_ID"] = t["TOKEN_ID"].astype("string").str.strip()
    t = t.drop_duplicates("TOKEN_ID").rename(columns={"SENTENCE_ID": "SENTENCE_ID_TOOL"})
    d = hand.merge(t, on="TOKEN_ID", how="left", indicator=True)
    d["IN_RESULTS"] = d.pop("_merge") == "both"
    if "SENTENCE_ID" not in d.columns:
        d["SENTENCE_ID"] = d.get("SENTENCE_ID_TOOL")
    elif "SENTENCE_ID_TOOL" in d.columns:
        d["SENTENCE_ID"] = d["SENTENCE_ID"].fillna(d["SENTENCE_ID_TOOL"])
    d = d.drop(columns=[c for c in ("SENTENCE_ID_TOOL",) if c in d.columns])

    f0s, f0e = _num(d.F0_START_HZ), _num(d.F0_END_HZ)
    d["F0_START_HZ"] = f0s.where(f0s > 0)
    d["F0_END_HZ"] = f0e.where(f0e > 0)
    d["CONTOUR_TOOL"] = d.pop("CONTOUR_CLASS").astype("string").str.strip().str.lower()
    d["START_DIFF_MS"] = (_num(d.SYLL_START_S) - _num(d.FINAL_SYLLABLE_START)) * 1000
    d["END_DIFF_MS"] = (_num(d.SYLL_END_S) - _num(d.FINAL_SYLLABLE_END)) * 1000
    with np.errstate(divide="ignore", invalid="ignore"):
        d["F0_START_DIFF_ST"] = 12 * np.log2(d.F0_START_HZ / _num(d.F0_ONSET_HZ).where(lambda x: x > 0))
        d["F0_END_DIFF_ST"] = 12 * np.log2(d.F0_END_HZ / _num(d.F0_OFFSET_HZ).where(lambda x: x > 0))
    d["CONTOUR_AGREE_5"] = d.CONTOUR_HAND == d.CONTOUR_TOOL
    d["CONTOUR_AGREE_3"] = d.CONTOUR_HAND.map(TO_3) == d.CONTOUR_TOOL.map(TO_3)
    notes = d["NOTE"] if "NOTE" in d.columns else pd.Series([None] * len(d), index=d.index)
    d["EAR_LABEL"] = notes.map(lambda n: note_label(n, "ear"))
    d["TRACK_LABEL"] = notes.map(lambda n: note_label(n, "track"))
    return d


# ---------------------------------------------------------------------------
def summarise(d: pd.DataFrame, ms: Tuple[float, float], st: Tuple[float, float], group: str) -> List[Dict]:
    rows: List[Dict] = []

    def add(measure: str, n: int, value: float, unit: str):
        rows.append({"GROUP": group, "MEASURE": measure, "UNIT": unit, "N": int(n),
                     "VALUE": None if value is None or (isinstance(value, float) and np.isnan(value)) else round(float(value), 4)})

    m = d[d.IN_RESULTS]
    for col, name in (("START_DIFF_MS", tr('final-syllable start')), ("END_DIFF_MS", tr('final-syllable end'))):
        a = m[col].abs().dropna()
        add(tr('{name}: median |hand - tool| (ms)', name=name), len(a), a.median() if len(a) else np.nan, "ms")
        for lim in ms:
            add(tr('{name}: share within {lim:g} ms', name=name, lim=lim), len(a), (a <= lim).mean() if len(a) else np.nan, "share")
    for col, name in (("F0_START_DIFF_ST", tr('F0 at start')), ("F0_END_DIFF_ST", tr('F0 at end'))):
        a = m[col].abs().dropna()
        add(tr('{name}: median |hand - tool| (ST)', name=name), len(a), a.median() if len(a) else np.nan, "ST")
        for lim in st:
            add(tr('{name}: share within {lim:g} ST', name=name, lim=lim), len(a), (a <= lim).mean() if len(a) else np.nan, "share")
    c = m[m.CONTOUR_HAND.isin(CLASSES) & m.CONTOUR_TOOL.isin(CLASSES)]
    h5, t5 = c.CONTOUR_HAND.tolist(), c.CONTOUR_TOOL.tolist()
    h3, t3 = [TO_3[x] for x in h5], [TO_3[x] for x in t5]
    add(tr('contour, 5 classes: agreement'), len(c), float(np.mean([a == b for a, b in zip(h5, t5)])) if len(c) else np.nan, "share")
    add(tr("contour, 5 classes: Cohen's kappa"), len(c), kappa(h5, t5) if len(c) else np.nan, "kappa")
    add(tr('contour, 3 classes: agreement'), len(c), float(np.mean([a == b for a, b in zip(h3, t3)])) if len(c) else np.nan, "share")
    add(tr("contour, 3 classes: Cohen's kappa"), len(c), kappa(h3, t3) if len(c) else np.nan, "kappa")
    e = d[d.EAR_LABEL.isin(CLASSES) & d.TRACK_LABEL.isin(CLASSES)]
    if len(e):
        add(tr('notes: ear label = track label'), len(e), float((e.EAR_LABEL == e.TRACK_LABEL).mean()), "share")
    return rows


def checks(d: pd.DataFrame, f0_flag: float) -> pd.DataFrame:
    out: List[Dict] = []

    def add(tok, sev, code, detail):
        out.append({"TOKEN_ID": tok, "SEVERITY": sev, "CHECK": code, "DETAIL": detail})

    for _, r in d.iterrows():
        tok = r.TOKEN_ID
        if not r.IN_RESULTS:
            add(tok, "CHECK", "NOT_IN_RESULTS", tr('no row with this TOKEN_ID in the results'))
        if pd.isna(_num(pd.Series([r.SYLL_START_S]))[0]) or pd.isna(_num(pd.Series([r.SYLL_END_S]))[0]):
            add(tok, "CHECK", "NO_SYLLABLE", tr('no final syllable marked'))
        lab = r.CONTOUR_HAND if isinstance(r.CONTOUR_HAND, str) else None
        if lab not in CLASSES:
            add(tok, "CHECK", "NO_CONTOUR", tr('contour label "{lab}" is not one of {classes}', lab=lab or "", classes=", ".join(CLASSES)))
        ear = r.EAR_LABEL
        if ear in CLASSES and lab in CLASSES and ear != lab:
            add(tok, "CHECK", "LABEL_VS_NOTE", tr('saved label "{lab}" but the note says "ear: {ear}"', lab=lab, ear=ear))
        if pd.isna(r.F0_START_HZ) and pd.isna(r.F0_END_HZ):
            add(tok, "INFO", "NO_F0", tr('no measurable F0 by hand: left out of the F0 measures'))
        for col, code, what in (("F0_START_DIFF_ST", "F0_START_GAP", tr('start')), ("F0_END_DIFF_ST", "F0_END_GAP", tr('end'))):
            v = r[col]
            if pd.notna(v) and abs(v) > f0_flag:
                hz = r.F0_START_HZ if code == "F0_START_GAP" else r.F0_END_HZ
                tz = r.F0_ONSET_HZ if code == "F0_START_GAP" else r.F0_OFFSET_HZ
                add(tok, "CHECK", code, tr('F0 at {what}: hand {hz:.1f} Hz vs tool {tz:.1f} Hz ({v:+.1f} ST): typo, octave error or another measuring point?',
                                          what=what, hz=float(hz), tz=float(tz), v=float(v)))
        floor = _num(pd.Series([r.get("PITCH_FLOOR_HZ")]))[0]
        if pd.notna(floor):
            for hz in (r.F0_START_HZ, r.F0_END_HZ):
                if pd.notna(hz) and abs(hz - floor) <= 2:
                    add(tok, "INFO", "F0_AT_FLOOR", tr('hand F0 {hz:.1f} Hz at the speaker\'s floor ({floor:g} Hz): creak?', hz=float(hz), floor=float(floor)))
                    break
    return pd.DataFrame(out, columns=["TOKEN_ID", "SEVERITY", "CHECK", "DETAIL"])


def confusion(d: pd.DataFrame, three: bool) -> pd.DataFrame:
    c = d[d.IN_RESULTS & d.CONTOUR_HAND.isin(CLASSES) & d.CONTOUR_TOOL.isin(CLASSES)]
    cats = ["fall", "rise", "plateau"] if three else CLASSES
    h = c.CONTOUR_HAND.map(TO_3) if three else c.CONTOUR_HAND
    t = c.CONTOUR_TOOL.map(TO_3) if three else c.CONTOUR_TOOL
    tab = pd.crosstab(pd.Categorical(h, cats), pd.Categorical(t, cats), dropna=False)
    tab.index.name, tab.columns.name = "hand", "tool"
    tab["n"] = tab.sum(axis=1)
    return tab


def _fmt(unit: str, value) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "-"
    if unit == "share":
        return f"{100 * value:.0f}%"
    if unit in ("kappa", "ST"):
        return f"{value:.2f}"
    return f"{value:.1f}"


# ---------------------------------------------------------------------------
def run(results: Path, hand_csv: Path, out: Optional[Path] = None, ms=(20.0, 50.0), st=(1.0, 2.0),
        f0_flag: float = 3.0, quiet: bool = False) -> Dict[str, pd.DataFrame]:
    hand = load_hand(hand_csv)
    tool = load_results(results)
    d = compare(hand, tool)
    rows = summarise(d, ms, st, "ALL")
    sents = sorted(x for x in d.SENTENCE_ID.dropna().unique()) if "SENTENCE_ID" in d else []
    if len(sents) > 1:
        for s in sents:
            rows += summarise(d[d.SENTENCE_ID == s], ms, st, str(s))
    sdf = pd.DataFrame(rows, columns=["GROUP", "MEASURE", "UNIT", "N", "VALUE"])
    chk = checks(d, f0_flag)
    c5, c3 = confusion(d, False), confusion(d, True)

    out = out or hand_csv.parent
    out.mkdir(parents=True, exist_ok=True)
    cols = ["TOKEN_ID", "SENTENCE_ID", "IN_RESULTS", "SYLL_START_S", "FINAL_SYLLABLE_START", "START_DIFF_MS",
            "SYLL_END_S", "FINAL_SYLLABLE_END", "END_DIFF_MS", "F0_START_HZ", "F0_ONSET_HZ", "F0_START_DIFF_ST",
            "F0_END_HZ", "F0_OFFSET_HZ", "F0_END_DIFF_ST", "CONTOUR_HAND", "CONTOUR_TOOL", "CONTOUR_AGREE_5",
            "CONTOUR_AGREE_3", "EAR_LABEL", "TRACK_LABEL"] + [c for c in ("NOTE",) if c in d.columns]
    tokens = d[[c for c in cols if c in d.columns]]
    xlsx = out / "validation_hand_compare.xlsx"
    try:
        with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
            sdf.to_excel(xw, sheet_name="SUMMARY", index=False)
            c5.to_excel(xw, sheet_name="CONFUSION_5")
            c3.to_excel(xw, sheet_name="CONFUSION_3")
            tokens.to_excel(xw, sheet_name="TOKENS", index=False)
            chk.to_excel(xw, sheet_name="CHECKS", index=False)
        tokens.to_csv(out / "validation_hand_compare.csv", index=False, encoding=CSV_ENCODING)
    except PermissionError:
        raise SystemExit(tr('Cannot write in {out}: is validation_hand_compare.xlsx or .csv open in Excel?', out=out))

    n_tok, n_in = len(d), int(d.IN_RESULTS.sum())
    lines = [tr('IntonaSphere AI - tool vs hand measurements'),
             tr('Hand CSV: {hand}   Results: {results}', hand=hand_csv, results=results),
             tr('{n_in} of {n_tok} hand tokens found in the results', n_in=n_in, n_tok=n_tok), ""]
    for g, sub in sdf.groupby("GROUP", sort=False):
        lines.append(tr('All tokens') if g == "ALL" else tr('Sentence {g}', g=g))
        for _, r in sub.iterrows():
            lines.append(f"  {r.MEASURE:<55s} {_fmt(r.UNIT, r.VALUE):>6s}   (n = {r.N})")
        lines.append("")
    lines.append(tr('Contour, 5 classes (rows: hand, columns: tool)'))
    lines.append(c5.to_string())
    lines.append("")
    n_check = int((chk.SEVERITY == "CHECK").sum())
    lines.append(tr('Checks: {n_check} to look at, {n_info} for information', n_check=n_check, n_info=int((chk.SEVERITY == "INFO").sum())))
    for _, r in chk.iterrows():
        lines.append(f"  [{r.SEVERITY:5s}] {r.TOKEN_ID:<14s} {r.CHECK:<15s} {r.DETAIL}")
    report = "\n".join(lines) + "\n"
    (out / "validation_hand_report.txt").write_text(report, encoding="utf-8")
    if not quiet:
        print(report)
        print(tr('Report: {value}   Details: {value2}', value=out / "validation_hand_report.txt", value2=xlsx))
    return {"summary": sdf, "tokens": tokens, "checks": chk, "confusion_5": c5, "confusion_3": c3}


def main():
    ap = argparse.ArgumentParser(description=tr('Agreement between the tool and hand measurements of a validation sample'))
    add_lang_option(ap)
    ap.add_argument("--results", required=True, help=tr('run_all output folder (intonasphere_results.xlsx or .csv)'))
    ap.add_argument("--hand", required=True, help=tr('hand-measurement CSV (one row per token)'))
    ap.add_argument("--out", help=tr('output folder (default: the folder of the hand CSV)'))
    ap.add_argument("--ms", type=float, nargs=2, default=[20.0, 50.0], metavar=("MS1", "MS2"),
                    help=tr('boundary tolerances in ms (default 20 50)'))
    ap.add_argument("--st", type=float, nargs=2, default=[1.0, 2.0], metavar=("ST1", "ST2"),
                    help=tr('F0 tolerances in semitones (default 1 2)'))
    ap.add_argument("--f0-flag", type=float, default=3.0,
                    help=tr('flag hand F0 values more than this many semitones from the tool (default 3)'))
    a = ap.parse_args()
    run(user_path(a.results), user_path(a.hand), user_path(a.out), tuple(a.ms), tuple(a.st), a.f0_flag)


if __name__ == "__main__":
    main()
