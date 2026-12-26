# IntonaSphere AI pipeline - version of 3 November 2026

One package with everything; it replaces all earlier zips.

| Command | What it does |
|---|---|
| `python3 -m modules.check_folder --folder F --speakers metadata/pfc_speaker_table_corrected.xlsx [--fix [--apply]] [--undo]` | Checks a data folder before processing. `--fix` proposes safe repairs, `--fix --apply` carries them out (renames, moves files to `_set_aside`, nothing deleted), `--undo` reverses them. |
| `python3 -m modules.run_all --folder F --out O --align pfc --speakers metadata/pfc_speaker_table_corrected.xlsx` | The full extraction: alignment, pitch, final-domain graph, F_ToBI graph and the 28-column DATASET with its CODEBOOK. |
| `python3 -m modules.run_all ... --realign` | Aligns every file again with WebMAUS from the sound and its text, ignoring existing TextGrids, so the whole set is aligned by one procedure. |
| `python3 -m modules.compare_runs --a O1 --b O2` | Compares two runs (e.g. your TextGrids vs. `--realign`): boundary differences in ms, cue differences, contour and nuclear agreement with kappa. |
| `python3 -m modules.selection --results O/intonasphere_results.xlsx` | Re-applies the token-selection rule after you edit `manual_overrides.csv`, without measuring again. Takes `--lang en|fr` like the other commands. |
| `python3 -m modules.review_list --results O/intonasphere_results.xlsx --folder F` + Praat: `praat/review_tokens.praat` | Lists the tokens to check by ear and eye, then opens them in Praat one at a time and writes your decisions. |
| `python3 -m modules.selftest --folder test_data` | Tests the installation on your computer. |
| `python3 -m modules.validate_ftobi --auto O/ftobi --checked O/ftobi` | Measures agreement between the F_ToBI proposals and an annotator's corrections. |
| `python3 -m modules.validate_hand --results O --hand validation_hand.csv` | Compares the tool with hand measurements of a validation sample: boundary differences in ms, F0 differences in semitones, contour agreement with kappa (5 and 3 classes), and checks for likely entry errors before the figures are reported. |
| `python3 -m modules.segment_media --media film.mp4 --srt film.srt --out F` | Cuts a long recording (audio or video) into one WAV + .txt per phrase, ready for `run_all`. Times from a CSV, subtitles, a TextGrid, an IntonaSphere transcript, or speech recognition. |
| `python3 -m modules.run_all ... --measure both` | Also measures the whole phrase (PHRASE_* columns: onset, offset, max, min, mean, range, change, slope), not only the final syllable. |
| `python3 -m modules.coding_table --results R1 R2 --design d.csv --corrections c.csv --out t.xlsx` | Builds one coding table from one or more runs: study design + measures + semitone formulas, values to check in Praat in orange, hand corrections in blue and logged. `--design-by question` for PFC. |
| `python3 install.py [--lang en|fr] [--yes] [--with-asr]` | Installs everything in English or French, remembers the language for every command, runs the self-test. Any command takes `--lang en` or `--lang fr`. |
| Praat: `praat/verify_final_domain.praat`, `draw_final_domain.praat`, `draw_ftobi.praat`, `check_ftobi.praat` (French: `*_fr.praat`) | Re-measure the values in Praat, draw both graphs in Praat, and correct the F_ToBI proposals. |
| Praat: `praat/validation_hand_measurements.praat`, `open_validation_token.praat` (French: `*_fr.praat`) | Measure a validation sample by hand, blind to the tool, for `validate_hand`; reopen any measured token to re-check it. |

## Added on 25 December 2026: data deposit

- **`modules.data_deposit`:** builds, on your own computer, the two records of a dataset beside the software record: `open/` (alignment, cue and F_ToBI TextGrids, the validation sample and the tool and hand measures, without the hand notes) and `audio/` (the analysed sentence clips, meant as restricted access). Each with a README, licence notice (CC BY-NC 4.0 by default), SHA-256 manifest and Zenodo metadata. It uploads nothing. See README.md, "Preparing a data deposit", and `DATA.md` at the top of the repository.
- **`DATA.md` / `DATA.fr.md`:** what the LSA 2027 deposit would hold, its licence and citation; status: waiting for the PFC team's permission.
- **`.gitignore`:** deposit folders are never committed.
- **Self-test:** a new step builds a deposit from the synthetic test run and checks the manifest and the missing notes column.

## Added on 25 December 2026: other languages

- **`--language`** now sets speech recognition as well as WebMAUS (e.g. `deu-DE`, `spa-ES`); before, speech recognition was always French. See README.md, "Other languages".
- **PFC sentence lookup** by file name is used only when the language is French.
- **F_ToBI is switched off** for other languages, since its categories describe French; the PARAMETERS sheet records it. The final-domain cues and contour classes are still computed.
- **Final-vowel check:** German vowels (long, lax, diphthongs) added beside the French ones; Spanish vowels were already covered. The backup syllabifier knows them too.
- **Self-test:** a new step checks the language codes, the French-only PFC lookup and the German and Spanish final vowels.

## Added on 24 December 2026: validation against hand measurements

- **`modules.validate_hand`:** matches a hand-measurement CSV to the results by `TOKEN_ID` and reports the final-syllable boundary differences, the F0 differences at the syllable start and end, and contour agreement with Cohen's kappa, for the whole sample and for each sentence, with the confusion table and the agreement between the ear's label and the track's label in the notes. Writes `validation_hand_report.txt`, `validation_hand_compare.xlsx` and `.csv`. See README.md, "Validating against hand measurements".
- **Checks before reporting:** a saved contour label that differs from the note's `ear:` label, hand and tool F0 more than 3 ST apart, tokens missing from the results, no syllable or contour label; F0 at the speaker's floor and tokens with no measurable F0 for information. They flag only; the hand CSV is never changed.
- **Praat scripts:** `praat/validation_hand_measurements.praat` measures the sample by hand, blind to the tool (empty TextGrid, speaker's range set, stop and resume); `praat/open_validation_token.praat` reopens any measured token from a list to re-check it. French: `*_fr.praat`.
- **Self-test:** a new step runs `validate_hand` on a synthetic hand CSV made from the test run and checks that a planted F0 typo is flagged.
- **French:** every new message is in `messages/fr.json`; the French README has the same section.

## Added on 5 November 2026

- **Praat review: cut the noise after the sentence.** For a recording that goes on after the sentence (breath or room noise), drag the end of the last word to where the voice stops and choose *Cut the noise after the last word*: the recording and its TextGrid are cut 0.05 s after that point (copies of both are kept in `review_backups/`). The token is noted in `manual_overrides.csv` with CHECKED = no, so after run_all re-measures it, it comes back in the review list only if it still needs a look.

## Added on 3 November 2026

- **Cached alignments:** a TextGrid reused from `aligned/` now records which text it was made from (`user_txt (cached)` or `pfc_texte_lu (cached)`), so the review list no longer asks you to listen for hesitations in recordings aligned from your own `.txt`. If your `.txt` has changed since the recording was aligned, it is aligned again. Tested by `tests/test_align_cache.py`.

- **Low or creaky endings (tune choice vs measures):** when the final syllable has fewer than 3 voiced frames or F0 on less than half of its vowel, that syllable alone is tracked again with a 50 Hz floor; the new F0 is accepted only if it continues the pitch line before it (no jump of 7 ST or more), `LOW_FLOOR_RESCUE = yes`, and the token is included and flagged. Otherwise `CREAKY_FINAL = yes` and the token becomes **Include – tune only**: used for tune choice, not for F0 measures (`USE_FOR_TUNE`, `USE_FOR_MEASURES`). The analysis sets count tokens usable for tune; `SENSITIVITY_SET` marks the tokens for the sensitivity analysis; TOKEN_FLOW_BY_SITE counts re-tracked and creaky endings per site. The review list has a check 4 (re-tracked endings), and the Praat review offers **Tune only** in place of "F0 only with a lower floor". Tested by `tests/test_rescue.py`.

- **Token selection:** every run writes SELECTION, TOKEN_FLOW and TOKEN_FLOW_BY_SITE sheets with a keep / exclude / check decision and its reason for every token, following the quality-control rules of the methodology. Manual decisions are read from `manual_overrides.csv`, which is never overwritten; `python -m modules.selection` re-applies the rule after you edit it, without re-measuring. Tested by `tests/test_selection.py`.
- **Checking tokens in Praat:** `python3 -m modules.review_list` lists the tokens that need ears and eyes (no F0 in the final syllable, articulation rate below 2 syll/s, final word group of TextGrids made from the PFC text), and `praat/review_tokens.praat` opens them one at a time (zoomed, 50–500 Hz), saves corrected TextGrids after a backup, and writes the decisions to `manual_overrides.csv`. Tested by `tests/test_review_list.py`.

## Added on 1 November 2026: English or French

- **Installer:** `python3 install.py` asks *Language / Langue*, installs the packages (optionally faster-whisper), runs the self-test and shows the next commands, all in the chosen language. The choice is saved in `~/.intonasphere/config.json`.
- **Every command in English or French:** messages, `--help`, reports and the README and CODEBOOK sheets of the workbook. Order of choice: `--lang`, then `INTONASPHERE_LANG`, then the saved choice, then the computer's language, then English.
- **Data unchanged:** column names, sheet names, file names, option values and F_ToBI labels are identical in both languages, so runs can be pooled and earlier results stay comparable.
- **French Praat scripts:** `praat/check_ftobi_fr.praat`, `draw_final_domain_fr.praat`, `draw_ftobi_fr.praat`, `verify_final_domain_fr.praat` (French forms and messages; same outputs).
- **App:** a *Language / Langue* selector in the sidebar of the Streamlit app.
- **French documentation:** `README.fr.md`, `TESTING.fr.md`, `PRAAT_VERIFICATION.fr.md`, `README_ftobi.fr.md`, `README_final_domain_visualizer.fr.md`, and the root `README.fr.md`.
- **Translation checks:** `tools/check_translations.py` (pipeline) and `../tools/check_app_translations.py` (app); see `messages/README.md`. The GitHub tests run them, the French self-test and the installer.

## Added on 20 October 2026

- **segment_media:** cuts films, interviews and long readings into phrase clips; padding never reaches into a neighbouring phrase, and speech-recognition loops over music are flagged.
- **Whole-phrase measures:** `run_all --measure both` (default `--measure final` keeps the old output unchanged).
- **coding_table:** corpus coding table with automatic QC flags (octave doubling at onset, halving or creak, values at the pitch floor or ceiling, low final-vowel F0, short final syllable, contour vs F_ToBI boundary disagreement, speech-recognition text) and a corrections file that doubles as the QC log.

## Included in this version

- **Alignment:** WebMAUS alignment in French for WAVs without a TextGrid (PFC text, your `.txt`, or speech recognition). Existing TextGrids are always used unchanged.
- **Pitch range:** two passes, with the first pass chosen by sex (men 60–300 Hz, women 100–500 Hz). The range is pooled per speaker, and octave errors are left out of the calculation. A voice that is unusual for its listed sex gets the broad 60–600 Hz first pass and is flagged.
- **Dataset:** the DATASET sheet has exactly the 28 released headings, every value computed by code, and the CODEBOOK defines each column.
- **Speaker table:** read from `metadata/pfc_speaker_table_corrected.xlsx`.
  - AGE_GROUP is recomputed by the median rule (median 44; age 44 counts as Older).
  - 81acc1 is corrected to 81aac1.
  - 64aji1 is confirmed male (PFC record).
- **Statement files (tw4):** the declarative control *Le village de Beaulieu est en grand émoi.*, labelled S4 (`xxxtw_S4`).
- **Speaker table:** 53 speakers; rcarn1, scajd1 and maabd1 added from their PFC records.
- **Folder checker:** quiet recordings are reported as low-level and usable, not as silent.
- **F_ToBI assistant:** proposes tones, breaks, AP/ip/IP and IPA tiers. A "?" marks low confidence. It also tests the left-edge phrasal tone of Beyssade et al. (2007).
- **Final syllable in the TextGrid:** FINAL-DOMAIN (IPA, word, times), FINAL-PHONES, CONTOUR and CUES tiers; the share of the final vowel with F0 is measured and flagged when below 50%.
- **Contour classes:** rise-fall and fall-rise added; the earlier three-way class is kept in CONTOUR_SLOPE_CLASS. The graphs draw two fitted lines for a turning contour, and the Praat check applies the same rule.
- **Praat scripts:** tested in Praat 7.0.
- **Test data:** synthetic recordings generated on demand, so no PFC audio is redistributed.
- **Re-alignment:** `--realign` aligns all files from the sound alone (plus its text) and records your original TextGrid in `USER_TEXTGRID`; `compare_runs` measures how much the results change.

`sample_outputs/` shows a run of this version on the synthetic recordings made by `test_data/make_test_data.py` (no corpus audio is included in the repository). It was made in the build environment with the built-in pitch tracker, so on your computer the values will differ slightly because Parselmouth uses Praat's own tracking.
