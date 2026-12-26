# validation_hand_measurements.praat  —  IntonaSphere AI
# Hand measurements for a validation sample, blind to the tool's values.
# Then run:  python -m modules.validate_hand --results <run folder> --hand <output folder>/validation_hand.csv
#
# Sample file: a CSV with one row per token and the columns
#   TOKEN_ID, SENTENCE_ID, SITE_ID, PITCH_FLOOR_HZ, PITCH_CEILING_HZ
#   (e.g. 64aab1tw_Q1, Q1, Biarritz, 143, 360; the range is the speaker's own, as in the run).
# Sounds are found by the PFC naming rule: 64aab1tw_Q1 -> 64aab1tw1.wav, ..._S4 -> ...tw4.wav.
#
# For each token the script
#   - opens the sound with a NEW, EMPTY TextGrid (never the automatic one), so the work stays blind:
#     tier 1 "word"   = the final word in orthography (e.g. Beaulieu),
#     tier 2 "phon"   = its syllables in phonetic transcription (e.g. bo | ljø),
#     tier 3 "phrase" = the PFC sentence across the whole sound, so you know what is read
#                       (standard PFC text only, no timing and nothing from IntonaSphere);
#   - sets Pitch > Pitch settings to the speaker's range (check it in the editor);
#   - takes the LAST labelled interval of tier 2 as the final syllable;
#   - lets you type F0 at the start and end of that syllable, note an octave error and
#     judge the contour by ear;
#   - saves your TextGrid as <TOKEN_ID>_hand.TextGrid and appends one line to validation_hand.csv.
# You can stop at any time; next time it skips the tokens already saved, and it reopens a
# token's saved TextGrid if there is one.
#
# Notes: start the note with "ear: <label>; track: <label>;" (e.g. "ear: fall; track: fall; creaky end"),
# so validate_hand can compare the ear with your reading of the pitch track and check the saved label.
# Before the first run, open any sound in Praat and turn on Pitch > Show pitch in the editor.

form Validation sample: hand measurements
    sentence Sample_file /path/to/validation_sample.csv
    sentence Audio_folder /path/to/wav_files
    sentence Output_folder /path/to/validation_hand
endform

if right$ (audio_folder$, 1) <> "/" and right$ (audio_folder$, 1) <> "\"
    audio_folder$ = audio_folder$ + "/"
endif
if right$ (output_folder$, 1) <> "/" and right$ (output_folder$, 1) <> "\"
    output_folder$ = output_folder$ + "/"
endif
createDirectory: output_folder$

header$ = "TOKEN_ID,SENTENCE_ID,SITE_ID,PITCH_FLOOR_HZ,PITCH_CEILING_HZ,WORD_LABEL,WORD_START_S,WORD_END_S,SYLL_LABEL,SYLL_START_S,SYLL_END_S,SYLL_DUR_MS,F0_START_HZ,F0_END_HZ,OCTAVE_ERROR,CONTOUR_HAND,NOTE,DATE"
results$ = output_folder$ + "validation_hand.csv"
if not fileReadable (results$)
    writeFileLine: results$, header$
endif
done$ = readFile$ (results$)

table = Read Table from comma-separated file: sample_file$
n = Get number of rows

for i to n
    selectObject: table
    token$ = Get value: i, "TOKEN_ID"
    sent$ = Get value: i, "SENTENCE_ID"
    site$ = Get value: i, "SITE_ID"
    floor = Get value: i, "PITCH_FLOOR_HZ"
    ceiling = Get value: i, "PITCH_CEILING_HZ"

    if index (done$, newline$ + token$ + ",") = 0
        # 64aab1tw_Q1 -> 64aab1tw1.wav ; S4 -> ...tw4.wav
        speaker$ = left$ (token$, index (token$, "_") - 1)
        wav$ = audio_folder$ + speaker$ + right$ (sent$, 1) + ".wav"
        lead$ = token$ + "," + sent$ + "," + site$ + "," + string$ (floor) + "," + string$ (ceiling)

        # the PFC sentence and its final word (standard text, for orientation only)
        if sent$ = "Q1"
            phrase$ = "Le Premier ministre ira-t-il à Beaulieu ?"
            final$ = "Beaulieu"
        elsif sent$ = "Q2"
            phrase$ = "Qu'est-ce qui a donc valu à Beaulieu ce grand honneur ?"
            final$ = "honneur"
        elsif sent$ = "Q3"
            phrase$ = "Comment, en plus, éviter les manifestations qui ont eu tendance à se multiplier lors des visites officielles ?"
            final$ = "officielles"
        elsif sent$ = "S4"
            phrase$ = "Le village de Beaulieu est en grand émoi."
            final$ = "émoi"
        else
            phrase$ = ""
            final$ = ""
        endif

        if not fileReadable (wav$)
            appendFileLine: results$, lead$, ",,,,,,,,,,,,audio file not found,", date$ ()
        else
            sound = Read from file: wav$
            tgfile$ = output_folder$ + token$ + "_hand.TextGrid"
            if fileReadable (tgfile$)
                tg = Read from file: tgfile$
            else
                selectObject: sound
                tg = To TextGrid: "word phon", ""
            endif
            # tier 3 "phrase": the sentence across the whole sound (added if missing)
            selectObject: tg
            nTiersNow = Get number of tiers
            if nTiersNow < 3
                Insert interval tier: 3, "phrase"
                Set interval text: 3, 1, phrase$
            endif
            selectObject: sound, tg
            View & Edit
            editor: tg
                nocheck Pitch settings: floor, ceiling, "Hertz", "raw autocorrelation", "automatic"
            endeditor

            beginPause: "Token " + string$ (i) + " of " + string$ (n) + ":  " + token$ + "  (" + site$ + ")"
                comment: "Phrase: " + phrase$
                comment: "Final word: " + final$
                comment: "0. Check that Pitch > Pitch settings is " + string$ (floor) + " - " + string$ (ceiling) + " Hz (this speaker's range)."
                comment: "1. Tier 1 (word): mark the start and end of the FINAL word (" + final$ + ") and type it."
                comment: "2. Tier 2 (phon): mark each syllable of that word and type its transcription (e.g. bo | ljø)."
                comment: "   The last labelled interval on tier 2 is taken as the final syllable."
                comment: "3. Click the pitch line at the start and at the end of the final syllable; read F0 in Hz."
                comment: "   No measurable F0: type 0 and judge the contour by ear."
                comment: "Note: start with  ear: <label>; track: <label>;  then anything else."
                comment: "Do not open the automatic TextGrid or the IntonaSphere output for this token."
                real: "F0 start (Hz)", 0
                real: "F0 end (Hz)", 0
                choice: "Octave error", 1
                    option: "no"
                    option: "yes"
                choice: "Contour", 1
                    option: "fall"
                    option: "rise"
                    option: "plateau"
                    option: "rise-fall"
                    option: "fall-rise"
                sentence: "Note", ""
            clicked = endPause: "Stop", "Skip", "Save and next", 3

            if clicked = 1
                removeObject: sound, tg
                removeObject: table
                exitScript: "Stopped. Your saved tokens are in " + results$
            elsif clicked = 3
                selectObject: tg
                nTiers = Get number of tiers

                # tier 1: last labelled interval = final word
                w1 = -1
                w2 = -1
                word$ = ""
                nInt = Get number of intervals: 1
                for k to nInt
                    lab$ = Get label of interval: 1, k
                    if lab$ <> ""
                        w1 = Get start time of interval: 1, k
                        w2 = Get end time of interval: 1, k
                        word$ = lab$
                    endif
                endfor

                # tier 2: last labelled interval = final syllable
                t1 = -1
                t2 = -1
                syll$ = ""
                if nTiers >= 2
                    nInt = Get number of intervals: 2
                    for k to nInt
                        lab$ = Get label of interval: 2, k
                        if lab$ <> ""
                            t1 = Get start time of interval: 2, k
                            t2 = Get end time of interval: 2, k
                            syll$ = lab$
                        endif
                    endfor
                endif
                Save as text file: tgfile$

                note$ = replace$ (note$, ",", ";", 0)
                note$ = replace$ (note$, """", "'", 0)
                word$ = replace$ (word$, ",", ";", 0)
                syll$ = replace$ (syll$, ",", ";", 0)
                if w1 = -1
                    note$ = "NO WORD MARKED; " + note$
                    wpart$ = ",,"
                else
                    wpart$ = "," + fixed$ (w1, 4) + "," + fixed$ (w2, 4)
                endif
                if t1 = -1
                    note$ = "NO SYLLABLE MARKED; " + note$
                    spart$ = ",,,"
                else
                    spart$ = "," + fixed$ (t1, 4) + "," + fixed$ (t2, 4) + "," + fixed$ ((t2 - t1) * 1000, 1)
                endif
                appendFileLine: results$, lead$, ",", word$, wpart$, ",", syll$, spart$, ",",
                ... fixed$ (f0_start, 1), ",", fixed$ (f0_end, 1), ",", octave_error$, ",",
                ... contour$, ",", note$, ",", date$ ()
            endif
            removeObject: sound, tg
        endif
    endif
endfor

removeObject: table
writeInfoLine: "All tokens done. Results: ", results$
appendInfoLine: "Next: python -m modules.validate_hand --results <run folder> --hand ", results$
