# open_validation_token_fr.praat  —  IntonaSphere AI (version française de open_validation_token.praat)
# Ouvre un énoncé de l'échantillon de validation, à tout moment après sa mesure : son son avec
# son <TOKEN_ID>_hand.TextGrid, la plage de F0 du locuteur (d'après le fichier d'échantillon) et
# une vue centrée sur la syllabe finale (le dernier intervalle étiqueté du tier phon). Choisissez
# l'énoncé dans une liste. Sert à revérifier une saisie signalée par modules.validate_hand.
# Consultation seulement : rien n'est enregistré. Pour garder une modification, enregistrez
# vous-même le TextGrid depuis l'éditeur (File > Save TextGrid as text file..., même nom, même dossier).
#
# Fichier d'échantillon et noms des sons comme dans validation_hand_measurements_fr.praat :
#   TOKEN_ID, SENTENCE_ID, SITE_ID, PITCH_FLOOR_HZ, PITCH_CEILING_HZ ;  64aab1tw_Q1 -> 64aab1tw1.wav
# Astuce : dans la fenêtre du script, File > Add to fixed menu... place ce script dans le menu de Praat.

form Ouvrir un énoncé de validation
    sentence Fichier_echantillon /chemin/vers/validation_sample.csv
    sentence Dossier_audio /chemin/vers/fichiers_wav
    sentence Dossier_manuel /chemin/vers/validation_hand
endform
sample_file$ = fichier_echantillon$
audio_folder$ = dossier_audio$
hand_folder$ = dossier_manuel$

if right$ (audio_folder$, 1) <> "/" and right$ (audio_folder$, 1) <> "\"
    audio_folder$ = audio_folder$ + "/"
endif
if right$ (hand_folder$, 1) <> "/" and right$ (hand_folder$, 1) <> "\"
    hand_folder$ = hand_folder$ + "/"
endif

table = Read Table from comma-separated file: sample_file$
n = Get number of rows
beginPause: "Ouvrir un énoncé de validation"
    comment: "Énoncé (" + string$ (n) + " dans l'échantillon) :"
    optionMenu: "Choix", 1
    for i to n
        selectObject: table
        tok$ = Get value: i, "TOKEN_ID"
        site$ = Get value: i, "SITE_ID"
        option: tok$ + "  (" + site$ + ")"
    endfor
clicked = endPause: "Annuler", "Ouvrir", 2
if clicked = 1
    removeObject: table
    exitScript ()
endif

row = choix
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
    exitScript: "Son introuvable : " + wav$
endif
if not fileReadable (tgfile$)
    exitScript: "TextGrid manuel introuvable : " + tgfile$
endif

sound = Read from file: wav$
dur = Get total duration
tg = Read from file: tgfile$

# syllabe finale = dernier intervalle étiqueté du tier 2 (phon)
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

writeInfoLine: "Ouvert : ", id$, "  (", site$, ", ", sent$, ")"
appendInfoLine: "Plage de F0 : ", floor, " - ", ceiling, " Hz, raw autocorrelation  (vérifiez Pitch > Pitch settings si elle semble fausse)"
if t1 >= 0
    appendInfoLine: "Syllabe finale : ", syll$, "   ", fixed$ (t1, 4), " - ", fixed$ (t2, 4), " s"
else
    appendInfoLine: "Aucun intervalle étiqueté sur le tier phon."
endif
appendInfoLine: "Consultation seulement. Pour garder une modification : File > Save TextGrid as text file... dans l'éditeur, même nom de fichier."
