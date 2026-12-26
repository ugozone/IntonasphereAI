# ftobi_full_check.praat
#
# Author:       Jamike Ugochukwu Okoroji
# Status:       PhD student
# Department:   Department of Modern Languages and Classics
# University:   The University of Alabama
# Dissertation: Prosodic Variation of Interrogatives in the French PFC Corpus (in progress)
# Year:         2026
#
# FULL hand correction of each token's F_ToBI TextGrid:
#   tones, breaks, AP / ip / IP phrases, and the word, syllable and phone
#   boundaries (the alignment), for every token used for tune choice.
#
# Open in Praat (Praat > Open Praat script...) and press Run.
# Reads   ftobi_check_list.tsv            (224 tokens, Q1 then Q2, Q3, S4)
# Works on COPIES in the folder ftobi_hand/ :
#   the first time a token opens, its ftobi/<name>_ftobi.TextGrid is copied to
#   ftobi_hand/<name>_ftobi_hand.TextGrid, and only that copy is edited and saved.
#   The pipeline never reads or writes ftobi_hand/, so a re-run cannot erase it,
#   and the original proposals stay untouched for comparison.
# Writes  ftobi_hand/ftobi_full_log.csv    (one line per finished token)
#
# Buttons:  "Stop for now"  saves your edits so far and quits; the token reopens
#           next time from your saved copy.
#           "Cannot label"  saves, marks the token as not labelable, goes on.
#           "Done, next"    saves, marks the token as finished, goes on.

form Full F_ToBI and alignment correction
    optionmenu: "Sentence", 1
        option: "all"
        option: "Q1"
        option: "Q2"
        option: "Q3"
        option: "S4"
endform

listFile$ = "ftobi_check_list.tsv"
handDir$ = "ftobi_hand"
logFile$ = handDir$ + "/ftobi_full_log.csv"
if not fileReadable (listFile$)
    exitScript: "Cannot find " + listFile$ + ". Keep this script in the pfc_results folder."
endif
createFolder: handDir$
if not fileReadable (logFile$)
    writeFileLine: logFile$, "TOKEN_ID,SENTENCE_ID,SITE_ID,MEASURED,AUTO_NUCLEAR,STATUS,HAND_TEXTGRID,NOTE,DATE"
endif

list = Read Table from tab-separated file: listFile$
n = Get number of rows

toDo = 0
done$ = readFile$ (logFile$)
for i to n
    selectObject: list
    id$ = Get value: i, "TOKEN_ID"
    s$ = Get value: i, "SENTENCE_ID"
    if (sentence$ = "all" or sentence$ = s$) and index (done$, newline$ + id$ + ",") = 0
        toDo += 1
    endif
endfor
if toDo = 0
    removeObject: list
    exitScript: "Nothing left to correct for this choice. Your log is in " + logFile$ + "."
endif

checked = 0
for i to n
    selectObject: list
    id$ = Get value: i, "TOKEN_ID"
    s$ = Get value: i, "SENTENCE_ID"
    done$ = readFile$ (logFile$)
    if (sentence$ = "all" or sentence$ = s$) and index (done$, newline$ + id$ + ",") = 0
        site$ = Get value: i, "SITE_ID"
        selection$ = Get value: i, "SELECTION"
        measured$ = Get value: i, "MEASURED"
        audio$ = Get value: i, "AUDIO"
        tgFile$ = Get value: i, "FTOBI_TEXTGRID"
        auto$ = Get value: i, "AUTO_NUCLEAR"
        floor = Get value: i, "FLOOR"
        ceiling = Get value: i, "CEILING"

        # hand copy: ftobi/xxx_ftobi.TextGrid -> ftobi_hand/xxx_ftobi_hand.TextGrid
        base$ = replace$ (tgFile$, "ftobi/", "", 1)
        base$ = replace$ (base$, ".TextGrid", "", 1)
        handFile$ = handDir$ + "/" + base$ + "_hand.TextGrid"
        resumed$ = ""
        if fileReadable (handFile$)
            tg = Read from file: handFile$
            resumed$ = "   (reopened from your saved copy)"
        else
            tg = Read from file: tgFile$
            Save as text file: handFile$
        endif
        # the program's working-note tiers are left out of your copy (the original keeps them)
        selectObject: tg
        nt = Get number of tiers
        for t from 0 to nt - 1
            k = nt - t
            tname$ = Get tier name: k
            if tname$ = "evidence" or tname$ = "nuc-edge" or tname$ = "misc"
                Remove tier: k
            endif
        endfor
        Rename: base$ + "_hand"
        Save as text file: handFile$
        snd = Read from file: audio$

        selectObject: snd, tg
        View & Edit
        editor: tg
            Pitch settings: floor, ceiling, "Hertz", "autocorrelation", "automatic"
        endeditor

        measNote$ = "Tune-only token: tones and phrasing matter most; boundaries are not measured."
        if measured$ = "yes"
            measNote$ = "Measured token: the final-syllable boundaries are used for the measures."
        endif

        checked += 1
        beginPause: "Token " + string$ (checked) + " of " + string$ (toDo) + resumed$
            comment: id$ + "   " + s$ + "   " + site$ + "   [" + selection$ + "]"
            comment: "Program's nuclear label: " + auto$
            comment: "Tiers: 1 tones   2 words   3 breaks   4 AP   5 ip   6 IP   7 syllables   8 phones"
            comment: "Correct in the window, following the F_ToBI guidelines:"
            comment: "  - tones (remove each ? only after checking), breaks, AP / ip / IP intervals;"
            comment: "  - word, syllable and phone boundaries wherever they are misplaced."
            comment: measNote$
            comment: "Your edits are saved to ftobi_hand/ when you press any button."
            sentence: "Note", ""
        clicked = endPause: "Stop for now", "Cannot label", "Done, next", 3

        # save the edited copy whatever the button
        selectObject: tg
        Save as text file: handFile$

        note$ = replace$ (note$, ",", ";", 0)
        note$ = replace$ (note$, """", "'", 0)
        if clicked = 1
            removeObject: snd, tg, list
            exitScript: "Stopped. Your edits to " + id$ + " are saved; it will reopen next time. Log: " + logFile$
        elsif clicked = 2
            status$ = "cannot label"
        else
            status$ = "done"
        endif
        appendFileLine: logFile$, id$, ",", s$, ",", site$, ",", measured$, ",", auto$, ",", status$, ",", handFile$, ",", note$, ",", date$ ()
        removeObject: snd, tg
    endif
endfor

removeObject: list
writeInfoLine: "Finished: ", checked, " token(s). Corrected TextGrids are in ", handDir$, "/, the log in ", logFile$, "."
