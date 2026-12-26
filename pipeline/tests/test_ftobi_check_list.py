"""Checks modules/ftobi_check_list.py: only tokens usable for tune choice are listed, in the order
Q1, Q2, Q3, S4, with paths relative to the results folder.

    cd pipeline && python tests/test_ftobi_check_list.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

import modules.ftobi_check_list as fcl


def main():
    with tempfile.TemporaryDirectory() as d:
        out, wavs = Path(d) / "results", Path(d) / "wavs"
        (out / "ftobi").mkdir(parents=True); wavs.mkdir()
        toks = [("aaa1tw_Q2", "aaa1tw2", "Q2", "yes", "yes"), ("aaa1tw_Q1", "aaa1tw1", "Q1", "yes", "no"),
                ("bbb1tw_Q1", "bbb1tw1", "Q1", "no", "no")]
        pd.DataFrame([{"TOKEN_ID": t, "SENTENCE_ID": s, "SITE_ID": "X", "SELECTION_DECISION": "Include – tune only" if m == "no" else "Include",
                       "USE_FOR_TUNE": u, "USE_FOR_MEASURES": m} for t, _, s, u, m in toks]).to_csv(out / "intonasphere_selection.csv", index=False)
        pd.DataFrame([{"TOKEN_ID": t, "AUDIO_FILE": f"{a}.wav", "NUCLEAR": "L* L%", "TONES": "aL Hi L* L%",
                       "NUCLEAR_UNCERTAIN": "False"} for t, a, *_ in toks]).to_csv(out / "ftobi" / "ftobi_tokens.csv", index=False)
        pd.DataFrame([{"TOKEN_ID": t, "PITCH_FLOOR_HZ": "75", "PITCH_CEILING_HZ": "300", "FINAL_SYLLABLE_START": "1.0",
                       "FINAL_SYLLABLE_END": "1.3", "FINAL_SYLLABLE_LABEL": "l j 2"} for t, *_ in toks]).to_csv(out / "intonasphere_results.csv", index=False)
        for _, a, *_ in toks:
            (wavs / f"{a}.wav").touch(); (out / "ftobi" / f"{a}_ftobi.TextGrid").touch()
        df = fcl.build_list(out, wavs)
        assert list(df.columns) == fcl.LIST_COLUMNS
        assert list(df["TOKEN_ID"]) == ["aaa1tw_Q1", "aaa1tw_Q2"], list(df["TOKEN_ID"])   # tune only, Q1 first
        assert df.loc[0, "AUDIO"] == "../wavs/aaa1tw1.wav" and df.loc[0, "FTOBI_TEXTGRID"] == "ftobi/aaa1tw1_ftobi.TextGrid"
        assert df.loc[0, "SELECTION"] == "Include - tune only" and df.loc[0, "MEASURED"] == "no"
    print("ftobi_check_list: OK")


if __name__ == "__main__":
    main()
