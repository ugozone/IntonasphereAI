# IntonaSphere AI: prosodic cues and F_ToBI from French recordings

**English** | [Français](README.fr.md)

## Install, in English or French

```bash
cd ~/IntonasphereAI/pipeline
python3 install.py            # Windows: python install.py
```

The installer first asks *Language / Langue* (1 English, 2 Français), then installs the packages, runs the self-test and shows the next commands, all in that language. The choice is remembered: every command then prints its messages, help and reports in that language, and writes the README and CODEBOOK sheets of the workbook in it.

- Change the language for one command: add `--lang fr` or `--lang en` (e.g. `python3 -m modules.run_all --lang fr ...`).
- Change it for good: `python3 install.py --lang en --no-pip --no-selftest --yes` (or `--lang fr`).
- Other ways: the `INTONASPHERE_LANG` environment variable (`en` or `fr`); without any choice, a French-language computer gets French.
- **Data never changes with the language.** Column names, sheet names, file names, option values and F_ToBI labels are the same in English and French, so results from both can be pooled and read by the same scripts.
- French Praat scripts: `praat/*_fr.praat` (same scripts, French forms and messages).
- Installer options: `--yes` (no questions), `--with-asr` (also faster-whisper), `--no-selftest`, `--no-pip`.


**Testing first:** see TESTING.md (`python -m modules.selftest --folder test_data`).
Checking values and drawing the graphs in Praat: see PRAAT_VERIFICATION.md.

## Cut a long recording into phrase clips

For a film, an interview or a long reading, `segment_media` cuts the recording into one WAV per phrase, each with a `.txt` holding its words. The folder it writes goes straight into `run_all`.

```bash
python -m modules.segment_media --media ~/Desktop/film.mp4 --srt ~/Desktop/film.srt --out ~/Desktop/film_clips
python -m modules.run_all --folder ~/Desktop/film_clips --out ~/Desktop/film_results --align any --measure both
```

| Where the phrase times come from | Option |
|---|---|
| Your own list (columns `start`, `end`, `text`, optional `id`, `label`) | `--segments list.csv` |
| A Praat TextGrid, e.g. a PFC transcription: each labelled interval of one tier becomes a clip | `--textgrid file.TextGrid` (`--tier NAME` to choose the tier) |
| Subtitles, e.g. the `.srt` IntonaSphere exports | `--srt file.srt` |
| An IntonaSphere transcript with `[12.34s - 15.67s] text` lines (`.docx` or `.txt`) | `--transcript file.docx` |
| Plain text with no times: faster-whisper finds each word's time and your sentences are matched to them | `--text file.txt` |
| Nothing: faster-whisper transcribes and the clips follow its sentences (check the `.txt` files) | *(no option)* |

Audio or video both work (WAV, MP3, M4A, MP4, MOV, ...; anything but WAV needs ffmpeg). The output folder also holds `segments.csv` (times in the original recording, text, clip name, notes to check) and a `<media>.TextGrid` with one interval per phrase, to open in Praat with the original audio. For a video, its audio track is saved as `<media>.wav`.

Options: `--prefix 11aab1_` adds the speaker code to every clip name, so clips from several recordings can share one folder; `--pad 0.15` seconds of context around each phrase; `--match '\?'` keeps only phrases whose text matches (here, questions); `--split segments` keeps the given segments as they are instead of one clip per sentence; `--keep-suspect` keeps phrases flagged as recognition loops.

Many recordings at once (macOS/Linux), each WAV with a same-name TextGrid, all clips in one folder:

```bash
for w in ~/Desktop/pfc_long/*.wav; do
  b=$(basename "$w" .wav)
  python -m modules.segment_media --media "$w" --textgrid "${w%.wav}.TextGrid" --prefix "${b}_" --out ~/Desktop/pfc_clips
done
```

Each run rewrites `segments.csv` and adds its own TextGrid, so give each recording its own `--out` folder if you need every `segments.csv`.

Safeguards:
- **Padding never reaches into a neighbouring phrase.** It stops halfway through the gap, so a clip cannot start with the end of someone else's line.
- **Recognition loops are left out.** The same text 3+ times in a row, or a long stretch with almost no words (music), is flagged `SUSPECT` in `segments.csv` and not written.
- **Several sentences in one segment** are split at `.`, `?`, `!` when word times are known (`--text` or speech recognition). From subtitles they stay whole and are flagged, so you can cut them by hand.
- **Misheard words** at the edge of a sentence (`--text` mode) are kept inside it, up to the neighbouring sentences; a sentence with few matched words is flagged, one with none is listed as `not found`.

## Check a folder before processing it

```bash
python -m modules.check_folder --folder ~/Desktop/pfc_all --speakers metadata/pfc_speaker_table_corrected.xlsx
```

This changes nothing. It reports unreadable or silent WAVs, missing or wrongly paired TextGrids, extra TextGrid versions, non-French WebMAUS alignments, speakers missing from the table, and what the pipeline will do with each file. The results are written to `folder_check_report.txt` and `folder_check.xlsx`, next to the folder.

**Fixing the folder.** Add `--fix` to see proposed fixes; nothing changes yet. Add `--fix --apply` to carry them out, and `--undo` to reverse them.
- **Renamed:** TextGrids with name typos get the name of their WAV (e.g. `maant1w4` → `maant1tw4`).
- **Moved to `pfc_all/_set_aside/`:** extra versions, TextGrids with no WAV, non-PFC files, unusable audio, and broken TextGrids (wrong length, missing tiers, non-French alignment). The pipeline then re-aligns those recordings with WebMAUS.
- **Nothing is deleted.** Every change is logged in `folder_fix_log.csv`.
- **Speaker codes that aren't in the table are left for you to decide.**

**Statement files (`xxxtw4.wav`).** These hold the opening sentence of the PFC text, *Le village de Beaulieu est en grand émoi.* They are processed as a declarative control: SENTENCE_ID = S4 (statement), TOKEN_ID = `xxxtw_S4`, QUESTION_TYPE = declarative. To leave them out, move them out of the folder.

## One command for everything

```bash
pip install -r requirements.txt
python -m modules.run_all --folder data/wavs --out outputs
```

For every WAV in the folder, the command runs these steps in one pass:

1. **Alignment.**
   - Your WebMAUS TextGrid is used as it is.
   - If there is no TextGrid, WebMAUS (French) is called with one of three texts:
     - your `.txt` file;
     - the PFC question text, worked out from the file name (`…tw1/2/3`);
     - a speech-recognition transcript.
2. **Pitch.** F0 is tracked once per file, using Praat through Parselmouth with a speaker-adaptive range. Both graphs use this same F0.
3. **Final-domain graph and cues:** `outputs/final_domain/x_final_domain.png` and `x_cues.TextGrid`.
4. **F_ToBI graph and annotation:** `outputs/ftobi/x_ftobi.png` and `x_ftobi.TextGrid`. The labels are proposals, to be checked in Praat.
5. **One workbook,** `outputs/intonasphere_results.xlsx`, with these sheets:

| Sheet | Contents |
|---|---|
| README | What each sheet holds |
| ALL_TOKENS | One row per recording: alignment source, final-domain cues, F_ToBI summary, figure paths, and `CONTOUR_VS_BOUNDARY_TONE` |
| FINAL_DOMAIN | Every final-syllable cue |
| FTOBI_TOKENS / FTOBI_SYLLABLES | The F_ToBI proposal and the evidence for each syllable |
| ALIGNMENT | Where each TextGrid came from |
| PARAMETERS | Every threshold used, so the run can be repeated exactly |

### Options

| Option | Effect |
|---|---|
| `--align none` | Use only existing TextGrids, with no WebMAUS or speech recognition. A file without a TextGrid still gets its final-domain graph, using automatic segmentation. |
| `--align pfc` | Call WebMAUS only for PFC file names and files that have a `.txt` |
| `--no-ftobi` / `--no-final-domain` | Produce only one of the two graphs |
| `--pitch-range 75 500` | Use a fixed pitch range instead of the speaker-adaptive one |
| `--measure both` | Also measure the whole phrase, not just the final syllable: `PHRASE_F0_ONSET_HZ`, `PHRASE_F0_MAX_HZ`, `PHRASE_F0_MIN_HZ`, `PHRASE_F0_OFFSET_HZ`, `PHRASE_F0_MEAN_HZ`, `PHRASE_F0_RANGE_ST`, `PHRASE_F0_CHANGE_ST`, `PHRASE_SLOPE_ST` (in the FINAL_DOMAIN sheet). The phrase runs from the first word (TextGrid word tier) or the first sounding stretch to the end of the final syllable. Default `--measure final` keeps the old output unchanged. |
| `--realign` | Ignore every existing TextGrid and align **all** files with WebMAUS from the sound and its text (PFC text, or your `.txt`). Your TextGrids are not changed; their names are kept in the `USER_TEXTGRID` column for comparison. Needs `--align pfc` or `--align any`. If WebMAUS fails for a file, that file falls back to automatic segmentation (it does not use your TextGrid), and the ALIGNMENT sheet says why. |

## Build a coding table for a study

`coding_table` puts the results of one or more `run_all` runs into one table: your study design on the left, the measures on the right, semitone formulas, and every value that needs a look in Praat coloured orange with the reason beside it.

```bash
# once per study: a design file to fill in (set, pair, phrase, gloss, expected contour...)
python -m modules.coding_table --results ~/Desktop/Rue_children/results ~/Desktop/Rue_shopkeeper/results --make-design ~/Desktop/rue_design.csv

# after every run
python -m modules.coding_table \
    --results Children=~/Desktop/Rue_children/results Shopkeeper=~/Desktop/Rue_shopkeeper/results \
    --design ~/Desktop/rue_design.csv --corrections ~/Desktop/rue_corrections.csv \
    --out ~/Desktop/rue_coding_table.xlsx
```

- `--results` takes results folders or files. `Label=path` names the speaker (or group) of that run; without it the label is the analysed folder's name.
- `--design` is a CSV whose only required column is `id` (the clip name, `07_wh`, or its number, `07`). Every other column is copied in your order. A `speaker` column wins over the run label.
- `--corrections` is a CSV with `id, column, value, note`: hand values measured in Praat. `column` is a header of the table (e.g. `F0 onset (Hz)`); an empty `value` blanks the cell. Corrected cells turn blue, and every change is listed in the CORRECTIONS sheet, so the table can be rebuilt identically after a rerun.

For PFC, write the design once per **question** instead of once per recording: `--design-by question` with a design file whose `question` column holds Q1, Q2, Q3, S4 (or 1, 2, ...). Each row fills in every speaker's recording of that question; the question comes from the recording's `SENTENCE_ID` or the end of its name (`…tw_Q3`).

```bash
python -m modules.coding_table --results ~/Desktop/pfc_results --make-design ~/Desktop/pfc_questions.csv --design-by question
python -m modules.coding_table --results ~/Desktop/pfc_results --design ~/Desktop/pfc_questions.csv --design-by question \
    --corrections ~/Desktop/pfc_corrections.csv --out ~/Desktop/pfc_coding_table.xlsx
```

When the run had a speaker table, the speaker ID, site, country, region group, age, age group, sex, question type and sentence are copied from its DATASET sheet, so the table can be filtered by region or question type directly (`--no-corpus-info` leaves them out). Without a `Label=`, a PFC recording's speaker is its speaker code.

Flagged in orange: an onset (or a max at the onset) 1.8 times the file's median F0 or more (octave doubling); an onset, offset or min 1/1.8 of the median or less (halving or creak); the pipeline's octave-jump flag; an onset or min within 1.5 ST of the pitch floor, a max within 1.5 ST of the ceiling; F0 on less than half of the final vowel; a final syllable under 120 ms; a contour class that disagrees with the F_ToBI boundary tone (fall with H%, rise with L%); words taken from speech recognition. A flag asks you to look; it does not change any value.

## Aligning everything from the sound alone (`--realign`) and comparing

So that the whole dataset is aligned by one documented procedure, run the extraction twice, into two output folders, then compare them:

```
python3 -m modules.run_all --folder ~/Desktop/pfc_all --out ~/Desktop/pfc_results --align pfc --speakers metadata/pfc_speaker_table_corrected.xlsx
python3 -m modules.run_all --folder ~/Desktop/pfc_all --out ~/Desktop/pfc_results_realigned --align pfc --realign --speakers metadata/pfc_speaker_table_corrected.xlsx
python3 -m modules.compare_runs --a ~/Desktop/pfc_results --b ~/Desktop/pfc_results_realigned
```

`compare_runs` uses only recordings that were aligned in both runs (add `--include-unaligned` to override, `--only-user-textgrids` to keep only files that had your own TextGrid in run A). It reports the final-syllable start/end difference in ms (and the share within 20 and 50 ms), the duration difference, the median difference and correlation of slope and F0 onset/peak/offset, and the agreement and Cohen's kappa for the contour class, the three-way slope class and the F_ToBI nuclear configuration. It writes `compare_runs_report.txt` and `compare_runs.xlsx` (SUMMARY, PER_FILE, CONTOUR_CROSSTAB) into the second folder. The files whose contour class differs are listed: open both graphs for those.

### `CONTOUR_VS_BOUNDARY_TONE`

The two analyses describe the end of the question in different ways.

- The final-domain **contour class** is based on the **slope**, the rate of change in ST/s.
- The F_ToBI **boundary tone** is based on the **size** of the movement: H% for a rise of at least +1.5 ST, L% for a fall of at least −1.5 ST.

A small, slow rise can therefore count as "rise" in one and as level, marked "?", in the other. This column reports `agree`, `agree (F_ToBI label uncertain)`, or `… : check`. Look at the `check` rows in Praat.

## Validating against hand measurements

To report how close the tool comes to a phonetician, measure a random sample of tokens by hand in Praat, blind to the tool's values, with `praat/validation_hand_measurements.praat` (French: `_fr.praat`). It opens each sound with an empty TextGrid, sets the speaker's pitch range, and writes one CSV row per token plus a `<TOKEN_ID>_hand.TextGrid`; you can stop and resume. Its sample file is a CSV with `TOKEN_ID, SENTENCE_ID, SITE_ID, PITCH_FLOOR_HZ, PITCH_CEILING_HZ`. `validate_hand` then compares the two:

```bash
python3 -m modules.validate_hand --results ~/Desktop/pfc_results \
    --hand ~/Desktop/pfc_results/validation_hand/validation_hand.csv
```

- The hand CSV needs `TOKEN_ID` (e.g. `64aab1tw_Q1`, as in the results), `SYLL_START_S`, `SYLL_END_S`, `F0_START_HZ`, `F0_END_HZ` and `CONTOUR_HAND` (fall, rise, plateau, rise-fall or fall-rise); `SENTENCE_ID`, `PITCH_FLOOR_HZ` and `NOTE` are used when present. An F0 of 0 means no measurable F0 by hand: the token is left out of the F0 measures only.
- Reported for the whole sample and for each sentence: the final-syllable start and end difference (median in ms, share within 20 and 50 ms), the F0 difference at the start and end of the syllable (median in semitones, share within 1 and 2 ST), and contour agreement with Cohen's kappa for 5 classes and for 3 (rise-fall counted as fall, fall-rise as rise), with the confusion table. A note that starts `ear: X; track: Y; ...` also gives the agreement between the ear's label and the annotator's reading of the pitch track.
- **Checks before you report the figures** (sheet CHECKS): a saved contour label that differs from the note's `ear:` label, hand and tool F0 more than 3 ST apart (`--f0-flag`; a typo, an octave error or another measuring point), a token missing from the results, no syllable or no contour label. F0 at the speaker's floor and tokens with no measurable F0 are listed for information. Nothing is changed: re-check a flagged token with `praat/open_validation_token.praat` (pick it from a list; it opens the sound, your TextGrid and the speaker's range, zoomed on the final syllable), correct the hand CSV yourself and run the command again.
- Output, next to the hand CSV (or `--out`): `validation_hand_report.txt`, `validation_hand_compare.xlsx` (SUMMARY, CONFUSION_5, CONFUSION_3, TOKENS, CHECKS) and `validation_hand_compare.csv`. `--ms` and `--st` change the tolerances.

## Preparing a data deposit

`data_deposit` builds, on your own computer, the folders to upload as a dataset beside the software record. It uploads nothing: check the folders, get the corpus owners' permission, then upload each folder as its own record.

```bash
python3 -m modules.data_deposit --results ~/Desktop/pfc_results --audio ~/Desktop/pfc_all \
    --hand ~/Desktop/pfc_results/validation_hand/validation_hand.csv \
    --sample ~/Desktop/pfc_results/validation_sample_seed2027.csv --out ~/Desktop/pfc_deposit
```

- `open/`: the TextGrid each token was measured on (its source, WebMAUS or yours, is in `MANIFEST.csv`), the cue TextGrids, the F_ToBI TextGrids, the validation sample, and per token the final-syllable start and end, F0 at start and end and the contour label, by the tool (`_TOOL`) and by hand (`_HAND`). The hand `NOTE` column is left out.
- `audio/`: the analysed sentence clips (the WAV files in the results, not full recordings), meant as restricted access (`--audio-access`); `--no-audio` leaves them out.
- Each folder gets a `README.md`, a `LICENSE.txt` (CC BY-NC 4.0 by default, `--license`), a `MANIFEST.csv` with the SHA-256 of every file, and a `zenodo_metadata.json`. `--corpus-citation` sets the corpus reference; files named in the results but not found are listed in `missing_files.txt`.
- Use a new, empty `--out` folder outside the repository: the deposit holds corpus data.

## Other languages

The measuring steps do not depend on French: finding the final syllable, the two-pass pitch range, the cues, the contour classes and the checks work the same way for any language. Set the alignment language with `--language`:

```bash
python3 -m modules.run_all --folder data/wavs --out outputs --language spa-ES
```

- `--language` takes a WebMAUS code, e.g. `fra-FR` (default), `deu-DE` (German), `spa-ES` (Spanish), `ita-IT`, `eng-US`. Speech recognition uses the same language.
- Give each recording a `.txt` file with the words spoken, or your own TextGrids (WebMAUS, MFA, SPPAS) with a syllable tier. The PFC sentence lookup by file name is used only for French.
- **F_ToBI is switched off** for other languages, because its categories describe French; the PARAMETERS sheet says so. The cues and contour classes are still computed.
- The final-vowel check (creak, F0 below the floor) recognises French, German and Spanish vowels. For another language, check the `FINAL_VOWEL` column.
- If WebMAUS cannot build the syllable tier, the backup syllabifier uses French onset rules: check the MAS tier in Praat.
- The thresholds (such as the 1.5 ST/s slope) were validated on French. Before reporting results for another language, measure a hand sample and run `validate_hand` (see above). The hand-measurement Praat script names the PFC sentences: replace them with your own.

## Pitch range (how F0 is tracked)

The range is set by two passes, after De Looze & Hirst (2008):

1. **First pass,** with a broad range chosen by sex from the speaker table: men 60–300 Hz, women 100–500 Hz, and 60–600 Hz when sex is unknown.
2. **Second pass,** with floor = 0.75 × the 25th percentile and ceiling = 1.5 × the 75th percentile of the first-pass F0.
   - First-pass frames more than 8 semitones from the speaker's median are left out of this calculation. These are octave errors: F0 wrongly halved or doubled.
   - The floor is never below 50 Hz.

**Pooling.** By default the first-pass values are pooled per **speaker**, so all of a speaker's recordings (tw1–tw4) get the same range. `--pitch-method file` sets the range for each recording on its own, which was the previous behaviour. `--no-sex-first-pass` uses 60–600 Hz for everyone. The method is recorded in PARAMETERS, and each file's range in ALL_TOKENS.

**Sex check.** A speaker whose median F0 is unusual for the sex given in the table (men above 165 Hz, women below 150 Hz) gets the broad 60–600 Hz first pass instead, and is listed in DATASET_WARNINGS so you can verify SEX. If the table is right, no action is needed. Example: 64aji1 is a man with a high voice (median about 170–180 Hz).

**Separate commands.** The final-domain and F_ToBI commands run on their own still use the per-file range.

## The dataset sheet (28 released headings)

```bash
python -m modules.run_all --folder data/wavs --out outputs --speakers metadata/pfc_speaker_table_corrected.xlsx
```

- **DATASET sheet** (also saved as `outputs/intonasphere_dataset.csv`): one row per recording. It has exactly the 28 headings of the released dataset, in the same order (TOKEN_ID … EXTRACTION_END), and every value is computed by code.
- **CODEBOOK sheet:** the definition, unit and source of each column. Cite it in the paper.
- **SPEAKERS sheet:** the speaker table as it was used.
- **DATASET_WARNINGS sheet:** recordings whose speaker is not in the table. Each warning suggests the closest code.
- **AGE_GROUP** is recomputed from AGE by the median split (median of all speakers in the table). An age equal to the median goes to the Older group; change this with `--age-tie Younger`. The median and the rule are recorded in PARAMETERS.
- **Codes:** `--speaker-fix TABLE_CODE=CORRECT_CODE` corrects a code in the table (e.g. `--speaker-fix 81acc1=81aac1`). `metadata/pfc_speaker_table_corrected.xlsx` already includes this correction.
- **No speaker table:** the demographic columns stay empty and everything else is still computed.

## The separate commands still work

| Command | Does |
|---|---|
| `python -m modules.final_domain_visualizer --folder X --out Y` | Final-domain graphs only (see `README_final_domain_visualizer.md`) |
| `python -m modules.ftobi_annotator --folder X --out Y [--align none]` | F_ToBI only (see `README_ftobi.md`) |
| `python -m modules.auto_align --folder X --out X` | WebMAUS TextGrids only, saved next to the WAVs |
| `python -m modules.validate_ftobi --auto Y --checked Y` | Agreement between the F_ToBI proposals and the corrections made in Praat |

## Windows

The pipeline runs on Windows 10/11 as well as macOS and Linux. It is tested on all three automatically (see the *Actions* tab on GitHub). The only differences are in how you type the commands:

| | macOS / Linux | Windows (PowerShell or Command Prompt) |
|---|---|---|
| Python command | `python3` | `python` (or `py`) |
| Install | `python3 -m pip install -r requirements.txt` | `python -m pip install -r requirements.txt` |
| Paths | `~/Desktop/pfc_all` | `~/Desktop/pfc_all` also works, or `C:\Users\yourname\Desktop\pfc_all` |
| Paths with spaces | `"~/My data/pfc_all"` | `"C:\Users\yourname\My data\pfc_all"` (always use quotes) |
| Several lines | end a line with `\` | PowerShell: end with `` ` `` (backtick); Command Prompt: put everything on one line |

Example (PowerShell, one line):

```
cd C:\Users\yourname\IntonasphereAI\pipeline
python -m modules.run_all --folder "~/Desktop/pfc_all" --out "~/Desktop/pfc_results" --align pfc --speakers metadata/pfc_speaker_table_corrected.xlsx
```

Notes:
- **Installing Python:** install it from python.org or Anaconda. With the python.org installer, tick **"Add python.exe to PATH"**.
- **Files open in Excel:** close `intonasphere_results.xlsx` (and the CSVs) before running again. Windows locks open files, and the pipeline stops at the start and names them, so a long run is never lost at the end.
- **CSV files:** they are saved as UTF-8 with a byte-order mark, so Excel on Windows shows accents and IPA symbols correctly.
- **Praat scripts:** they work the same in Praat for Windows. In the script forms you can paste folder paths with either `\` or `/`.

## Checking the results in Praat

- **F_ToBI:** run `praat/check_ftobi.praat` (French: `praat/check_ftobi_fr.praat`) on `outputs/ftobi`, correct each file and save it as `*_checked.TextGrid`. Then run `validate_ftobi`.
- **Final-domain cues:** open `x.wav` together with `outputs/final_domain/x_cues.TextGrid`. The CUES tier marks every measured point with its time and value.
