"""
IntonaSphere AI - self-test on your own computer
================================================

    python -m modules.selftest --folder test_data

If the folder has no WAV files, two synthetic test recordings are created in it first
(test_data/make_test_data.py; no real speaker or corpus data, so the repository can be public):
    synth_question.wav  + synth_question.TextGrid    (WAV + TextGrid route; F_ToBI)
    synth_statement.wav + synth_statement.txt        (WAV + .txt -> WebMAUS route)
To test with real speech, point --folder at a small folder of your own recordings, e.g.
    xxx1tw1.wav + xxx1tw1.TextGrid          (WAV + your TextGrid)
    xxx1tw2.wav                             (PFC name, no TextGrid -> WebMAUS with PFC text)
    my_sentence.wav + my_sentence.txt       (any name + text file -> WebMAUS with your text)
    other_recording.wav                     (nothing else -> speech recognition -> WebMAUS)

It checks, in order, and writes selftest_report.txt (send it back if anything fails):
  1. Python and the required / optional packages
  2. Praat pitch through Parselmouth (otherwise the built-in tracker is used)
  3. Internet access to WebMAUS (one real alignment, French)
  4. Speech recognition (only if faster-whisper is installed)
  5. The full pipeline (modules.run_all) on the folder
  6. The outputs: graphs, TextGrids readable by Praat's format, workbook sheets
Nothing in the input folder is changed, except x.asr.txt files written by speech recognition.
"""
from __future__ import annotations

from . import user_path, CSV_ENCODING

import argparse
import importlib
import platform
import shutil
import sys
import time
import traceback
from pathlib import Path
from .i18n import t as tr, add_lang_option

LINES = []


def log(status: str, what: str, detail: str = ""):
    line = f"[{status:4s}] {what}" + (f"  -  {detail}" if detail else "")
    LINES.append(line)
    print(line)


def check_packages():
    req = ["numpy", "scipy", "pandas", "matplotlib", "openpyxl", "requests"]
    opt = {"parselmouth": "praat-parselmouth (Praat's own pitch; strongly recommended)",
           "faster_whisper": "faster-whisper (only for recordings with no TextGrid and no .txt)"}
    ok = True
    for m in req:
        try:
            mod = importlib.import_module(m)
            log("PASS", tr('package {m}', m=m), getattr(mod, "__version__", ""))
        except Exception:
            log("FAIL", tr('package {m}', m=m), tr('pip install {m}', m=m))
            ok = False
    for m, why in opt.items():
        try:
            mod = importlib.import_module(m)
            log("PASS", tr('package {m}', m=m), getattr(mod, "__version__", ""))
        except Exception:
            log("WARN", tr('package {m} not installed', m=m), why)
    return ok


def check_webmaus(folder: Path, work: Path):
    from .auto_align import webmaus, pfc_text, read_txt
    from .final_domain_visualizer import read_textgrid
    wavs = sorted(folder.glob("*.wav"))
    pick = None
    for w in wavs:
        t = read_txt(w.with_suffix(".txt")) if w.with_suffix(".txt").exists() else pfc_text(w)
        if t:
            pick = (w, t); break
    if pick is None:
        log("SKIP", tr('WebMAUS'), tr('no WAV with a .txt or a PFC name in the folder'))
        return
    w, t = pick
    dest = work / f"{w.stem}_webmaus_test.TextGrid"
    t0 = time.time()
    try:
        how = webmaus(w, t, dest, retries=1)
        tg = read_textgrid(dest)
        names = [x.name for x in tg.tiers]
        need = ["ORT-MAU", "MAU", "MAS"]
        miss = [n for n in need if n not in names]
        log("PASS" if not miss else "FAIL", tr('WebMAUS alignment of {name} ({value:.0f} s)', name=w.name, value=time.time() - t0),
            tr('service: {how}; tiers: {join}', how=how, join=', '.join(names)) + (tr('; MISSING {miss}', miss=miss) if miss else ""))
        mau = tg.get("MAU")
        foreign = sorted({iv.label for iv in mau.intervals if iv.label in {"I", "aU", "?", "e:", "i:", "a:"}}) if mau else []
        log("WARN" if foreign else "PASS", tr('WebMAUS used the French model'),
            tr('non-French symbols {foreign}', foreign=foreign) if foreign else tr('no German/English SAMPA symbols'))
    except Exception as e:
        log("FAIL", tr('WebMAUS alignment'), f"{e}"[:400] + tr('  (internet? firewall? BAS server down? -> files WITH a TextGrid still work; try again later or use --align none)'))


def check_asr(folder: Path):
    try:
        importlib.import_module("faster_whisper")
    except Exception:
        log("SKIP", tr('speech recognition'), tr('faster-whisper not installed'))
        return
    from .auto_align import asr_text, pfc_text
    wavs = [w for w in sorted(folder.glob("*.wav"))]
    if not wavs:
        return
    w = wavs[0]
    t0 = time.time()
    try:
        txt = asr_text(w)
        ref = pfc_text(w)
        log("PASS", tr('speech recognition on {name} ({value:.0f} s)', name=w.name, value=time.time() - t0), f"'{txt[:90]}'"
            + (tr("  | expected: '{value}'", value=ref[:60]) if ref else ""))
    except Exception as e:
        log("FAIL", tr('speech recognition'), str(e)[:300])


def check_pipeline(folder: Path, out: Path, align: str):
    from .run_all import run
    from .final_domain_visualizer import read_textgrid
    import pandas as pd
    try:
        df = run(folder, out, align=align)
    except Exception:
        log("FAIL", tr('pipeline modules.run_all'), traceback.format_exc()[-600:])
        return
    n = len(df)
    fd_ok = int((df.get("FINAL_DOMAIN_STATUS") == "completed").sum())
    ft_ok = int((df.get("FTOBI_STATUS") == "completed").sum())
    log("PASS" if fd_ok == n else "WARN", tr('final-domain graphs'), f"{fd_ok}/{n}")
    log("PASS" if ft_ok == n else "WARN", tr('F_ToBI graphs'), f"{ft_ok}/{n}"
        + ("" if ft_ok == n else tr('  (files without alignment are skipped: see ALIGNMENT sheet)')))
    for _, r in df.iterrows():
        if r.get("FINAL_DOMAIN_STATUS") != "completed" or r.get("FTOBI_STATUS") != "completed":
            note = r.get("FTOBI_ERROR") if isinstance(r.get("FTOBI_ERROR"), str) else r.get("ALIGNMENT_NOTE", "")
            log("INFO", f"  {r['AUDIO_FILE']}", tr('alignment={get} text={get2} final-domain={get3} F_ToBI={get4} {value}', get=r.get('ALIGNMENT_SOURCE'), get2=r.get('TEXT_SOURCE'), get3=r.get('FINAL_DOMAIN_STATUS'), get4=r.get('FTOBI_STATUS'), value=str(note)[:150]))
    bad = []
    for tg in list((out / "ftobi").glob("*_ftobi.TextGrid")) + list((out / "final_domain").glob("*_cues.TextGrid")):
        try:
            read_textgrid(tg)
        except Exception as e:
            bad.append(f"{tg.name}: {e}")
    log("PASS" if not bad else "FAIL", tr('output TextGrids re-read in Praat format'), "; ".join(bad)[:300] or tr("all readable"))
    pngs = len(list(out.rglob("*.png")))
    log("PASS" if pngs else "FAIL", tr('graphs written'), tr('{pngs} PNG files', pngs=pngs))
    try:
        sheets = pd.ExcelFile(out / "intonasphere_results.xlsx").sheet_names
        need = {"README", "ALL_TOKENS", "ALIGNMENT", "PARAMETERS", "SELECTION", "TOKEN_FLOW"}
        log("PASS" if need <= set(sheets) else "FAIL", tr('workbook'), ", ".join(sheets))
    except Exception as e:
        log("FAIL", tr('workbook'), str(e))
    try:
        from .selection import SELECTION_COLUMNS, DECISION_ORDER
        sel = pd.read_excel(out / "intonasphere_results.xlsx", sheet_name="SELECTION")
        ok = list(sel.columns) == SELECTION_COLUMNS and len(sel) >= n and \
            sel["SELECTION_DECISION"].isin(DECISION_ORDER).all() and sel["AUTO_REASON"].notna().all()
        log("PASS" if ok else "FAIL", tr('token selection'),
            ", ".join(f"{k}: {v}" for k, v in sel["SELECTION_DECISION"].value_counts().items()))
    except Exception as e:
        log("FAIL", tr('token selection'), str(e))
    if "CONTOUR_VS_BOUNDARY_TONE" in df:
        chk = df["CONTOUR_VS_BOUNDARY_TONE"].astype(str).str.contains("check").sum()
        log("INFO", tr('contour vs boundary tone'), tr("{chk} file(s) marked 'check' (look at them in Praat)", chk=chk))
    check_validate_hand(out, df)
    check_data_deposit(folder, out)
    check_languages()


def check_data_deposit(folder: Path, out: Path):
    """modules.data_deposit on the test run: annotation and sound folders, manifest with SHA-256,
    validation measures without the hand notes. Uses only the synthetic recordings."""
    from .data_deposit import run as deposit_run
    import pandas as pd
    dest = out.parent / "deposit_selftest"
    try:
        shutil.rmtree(dest, ignore_errors=True)
        hand = out / "validation_hand_selftest.csv"
        c = deposit_run(out, folder, dest, hand if hand.exists() else None, quiet=True)
        man = pd.read_csv(dest / "open" / "MANIFEST.csv", encoding=CSV_ENCODING)
        meas = dest / "open" / "validation" / "validation_measures.csv"
        no_notes = (not meas.exists()) or "NOTE" not in pd.read_csv(meas, encoding=CSV_ENCODING).columns
        ok = (c["open_files"] > 0 and c["audio_files"] > 0 and man["SHA256"].str.len().eq(64).all() and no_notes
              and (dest / "audio" / "zenodo_metadata.json").exists())
        log("PASS" if ok else "FAIL", tr('data-deposit folders'),
            tr('{open_files} annotation file(s), {audio_files} sound file(s), manifest with SHA-256, no hand notes: {ok}',
               open_files=c["open_files"], audio_files=c["audio_files"], ok=ok))
    except Exception:
        log("FAIL", tr('data-deposit folders'), traceback.format_exc()[-600:])


def check_languages():
    """Other alignment languages: speech-recognition code, PFC text only for French, and the
    final-vowel check recognising German and Spanish vowels (no network, no corpus data)."""
    try:
        from .auto_align import asr_language, is_french, get_text
        from .final_domain_visualizer import final_vowel_coverage
        import numpy as np
        ok = asr_language("fra-FR") == "fr" and asr_language("deu-DE") == "de" and asr_language("spa-ES") == "es" \
            and asr_language("xxx-XX") is None and is_french("fra-FR") and not is_french("deu-DE")
        tmp = Path(__import__("tempfile").mkdtemp())
        wav = tmp / "abc1tw1.wav"
        wav.write_bytes(b"")
        pfc_fr = get_text(wav, "pfc", "small", "fra-FR")[1] == "pfc_texte_lu"
        pfc_de = get_text(wav, "pfc", "small", "deu-DE") == ("", "")
        class _Iv:
            def __init__(self, s, e, l): self.start, self.end, self.label = s, e, l
        class _Tier:
            def __init__(self, ivs): self.intervals = ivs
        class _TG:
            def __init__(self, ivs): self.t = _Tier(ivs)
            def get(self, name): return self.t if name == "MAU" else None
        t = np.arange(0, 0.5, 0.01)
        f0 = np.where(t < 0.3, 120.0, np.nan)
        found = []
        for lab in ("I", "a:", "e"):                    # German lax, German long, Spanish
            cov = final_vowel_coverage(_TG([_Iv(0.0, 0.1, "b"), _Iv(0.1, 0.5, lab)]), _Iv(0.0, 0.5, "x"), t, f0)
            found.append(cov["FINAL_VOWEL"] == lab)
        ok = ok and pfc_fr and pfc_de and all(found)
        log("PASS" if ok else "FAIL", tr('other languages'),
            tr('speech-recognition codes, PFC text for French only, German and Spanish final vowels: {value}', value=ok))
    except Exception:
        log("FAIL", tr('other languages'), traceback.format_exc()[-600:])


def check_validate_hand(out: Path, df):
    """modules.validate_hand on a synthetic hand CSV made from the run: the boundaries are moved
    by 10 ms, F0 is copied, the contour labels are copied, and the first token gets an F0 typo
    (one octave down) that the checks must flag."""
    from .validate_hand import run as validate_run
    import pandas as pd
    try:
        t = df[df["FINAL_SYLLABLE_START"].notna() & df["F0_ONSET_HZ"].notna()].copy()
        if t.empty:
            log("SKIP", tr('validation against hand measurements'), tr('no token with a final syllable and F0'))
            return
        hand = pd.DataFrame({"TOKEN_ID": t["TOKEN_ID"], "SENTENCE_ID": t["SENTENCE_ID"],
                             "SYLL_START_S": t["FINAL_SYLLABLE_START"] + 0.010, "SYLL_END_S": t["FINAL_SYLLABLE_END"] - 0.010,
                             "F0_START_HZ": t["F0_ONSET_HZ"], "F0_END_HZ": t["F0_OFFSET_HZ"],
                             "CONTOUR_HAND": t["CONTOUR_CLASS"], "NOTE": ""})
        hand.iloc[0, hand.columns.get_loc("F0_START_HZ")] = float(hand.iloc[0]["F0_START_HZ"]) / 2
        hand_csv = out / "validation_hand_selftest.csv"
        hand.to_csv(hand_csv, index=False, encoding=CSV_ENCODING)
        res = validate_run(out, hand_csv, out / "validation_hand_selftest", quiet=True)
        s = res["summary"]
        s = s[s.GROUP == "ALL"].set_index("MEASURE")["VALUE"]
        start_ms = s[tr('{name}: median |hand - tool| (ms)', name=tr('final-syllable start'))]
        agree = s[tr('contour, 5 classes: agreement')]
        flagged = bool(((res["checks"].CHECK == "F0_START_GAP") & (res["checks"].TOKEN_ID == hand.iloc[0]["TOKEN_ID"])).any())
        ok = abs(start_ms - 10) < 0.5 and agree == 1 and flagged
        log("PASS" if ok else "FAIL", tr('validation against hand measurements'),
            tr('{n} token(s): start difference {start_ms:.1f} ms, contour agreement {agree:.0%}, F0 typo flagged: {flagged}',
               n=len(hand), start_ms=start_ms, agree=agree, flagged=flagged))
    except Exception:
        log("FAIL", tr('validation against hand measurements'), traceback.format_exc()[-600:])


def main():
    ap = argparse.ArgumentParser(description=tr('IntonaSphere AI self-test'))
    add_lang_option(ap)
    ap.add_argument("--folder", required=True, help=tr('small test folder (WAVs, optional TextGrids / .txt)'))
    ap.add_argument("--out", default="outputs_selftest")
    ap.add_argument("--align", choices=["none", "pfc", "any"], default="any")
    ap.add_argument("--skip-network", action="store_true", help=tr('do not contact WebMAUS'))
    a = ap.parse_args()
    folder, out = user_path(a.folder), user_path(a.out)
    if not any(p.suffix.lower() == ".wav" for p in folder.glob("*")) and (folder / "make_test_data.py").exists():
        import runpy
        runpy.run_path(str(folder / "make_test_data.py"), run_name="__main__")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    log("INFO", tr('system'), tr('Python {value} on {platform}', value=sys.version.split()[0], platform=platform.platform()))
    log("INFO", tr('test folder'), tr('{resolve}  ({n_items} WAV, {n_items2} TextGrid, {n_items3} txt)', resolve=folder.resolve(), n_items=len(list(folder.glob('*.wav'))), n_items2=len(list(folder.glob('*.TextGrid'))), n_items3=len(list(folder.glob('*.txt')))))
    print(tr('\n1. packages')); ok = check_packages()
    if not ok:
        log("FAIL", tr('stopping'), tr('install the missing packages first: pip install -r requirements.txt'))
    else:
        print(tr('\n2. pitch engine'))
        from .final_domain_visualizer import HAVE_PARSELMOUTH
        log("PASS" if HAVE_PARSELMOUTH else "WARN", tr('pitch engine'),
            tr('Praat via Parselmouth') if HAVE_PARSELMOUTH else tr('built-in tracker (pip install praat-parselmouth)'))
        print(tr('\n3. WebMAUS'))
        if a.skip_network or a.align == "none":
            log("SKIP", tr('WebMAUS'), tr('--skip-network / --align none'))
        else:
            check_webmaus(folder, out)
        print(tr('\n4. speech recognition'))
        if a.align == "any":
            check_asr(folder)
        else:
            log("SKIP", tr('speech recognition'), tr('--align {align}', align=a.align))
        print(tr('\n5-6. full pipeline'))
        check_pipeline(folder, out / "run", "none" if a.skip_network else a.align)
    fails = sum(l.startswith("[FAIL") for l in LINES)
    warns = sum(l.startswith("[WARN") for l in LINES)
    summary = tr('\nRESULT: {value}, {warns} warning(s)', value=tr('ALL PASSED') if not fails else tr('{n} FAILED', n=fails), warns=warns)
    print(summary)
    (out / "selftest_report.txt").write_text("\n".join(LINES) + "\n" + summary + "\n", encoding="utf-8")
    print(tr('Report: {value}   Outputs to inspect: {value2}', value=out / 'selftest_report.txt', value2=out / 'run'))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
