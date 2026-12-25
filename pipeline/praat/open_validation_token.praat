# open_validation_token.praat  —  IntonaSphere AI
# Opens one token of the validation sample, any time after it was measured: its sound with
# its <TOKEN_ID>_hand.TextGrid, the speaker's pitch range (from the sample file) and a view
# zoomed on the final syllable (the last labelled interval on the phon tier). Pick the token
# from a list. Use it to re-check an entry that modules.validate_hand flagged.
# View only: nothing is saved. To keep a change, save the TextGrid yourself from the editor
# (File > Save TextGrid as text file..., same name, same folder).
#
# Sample file and sound names as in validation_hand_measurements.praat:
#   TOKEN_ID, SENTENCE_ID, SITE_ID, PITCH_FLOOR_HZ, PITCH_CEILING_HZ;  64aab1tw_Q1 -> 64aab1tw1.wav
# Tip: in the script window, File > Add to fixed menu... puts this script in Praat's menu.

form Open a validation token
    sentence Sample_file /path/to/validation_sample.csv
    sentence Audio_folder /path/to/wav_files
    sentence Hand_folder /path/to/validation_hand
endform

if right$ (audio_folder$, 1) <> "/" and right$ (audio_folder$, 1) <> "\"
    audio_folder$ = audio_folder$ + "/"
endif
if right$ (hand_folder$, 1) <> "/" and right$ (hand_folder$, 1) <> "\"
    hand_folder$ = hand_folder$ + "/"
endif

table = Read Table from comma-separated file: sample_file$
n = Get number of rows
beginPause: "Open a validation token"
    comment: "Token (" + string$ (n) + " in the sample):"
    optionMenu: "Token", 1
    for i to n
        selectObject: table
        tok$ = Get value: i, "TOKEN_ID"
        site$ = Get value: i, "SITE_ID"
        option: tok$ + "  (" + site$ + ")"
    endfor
clicked = endPause: "Cancel", "Open", 2
if clicked = 1
    removeObject: table
    exitScript ()
endif

row = token
selectObject: table
id$ = Get value: row, "TOKEN_ID"
sent$ = Get value: row, "SENTENCE_ID"
site$ = Get value: row, "SITE_ID"
floor = Get value: row, "PITCH_FLOOR_HZ"
ceiling = Get value: row, "PITCH_CEILING_HZ"
removeObject: table

speaker$ = left$ (id$, index (id$, "_") - 1)
wav$ = audio_folder$ + speaker$ + right$ (sent$, 1) + ".wav"
tgfile$ = hand_folder$ + id$ + "_hand.TextGrid"
if not fileReadable (wav$)
    exitScript: "Sound not found: " + wav$
endif
if not fileReadable (tgfile$)
    exitScript: "Hand TextGrid not found: " + tgfile$
endif

sound = Read from file: wav$
dur = Get total duration
tg = Read from file: tgfile$

# final syllable = last labelled interval on tier 2 (phon)
t1 = -1
t2 = -1
syll$ = ""
nTiers = Get number of tiers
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

selectObject: sound, tg
View & Edit
editor: tg
    nocheck Pitch settings: floor, ceiling, "Hertz", "raw autocorrelation", "automatic"
    if t1 >= 0
        nocheck Zoom: max (0, t1 - 0.15), min (dur, t2 + 0.15)
    endif
endeditor

writeInfoLine: "Opened ", id$, "  (", site$, ", ", sent$, ")"
appendInfoLine: "Pitch range: ", floor, " - ", ceiling, " Hz, raw autocorrelation  (check Pitch > Pitch settings if it looks wrong)"
if t1 >= 0
    appendInfoLine: "Final syllable: ", syll$, "   ", fixed$ (t1, 4), " - ", fixed$ (t2, 4), " s"
else
    appendInfoLine: "No labelled interval on the phon tier."
endif
appendInfoLine: "View only. To keep an edit: File > Save TextGrid as text file... in the editor, same file name."
