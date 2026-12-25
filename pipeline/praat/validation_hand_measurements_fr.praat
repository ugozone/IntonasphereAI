# validation_hand_measurements_fr.praat  —  IntonaSphere AI (version française de validation_hand_measurements.praat)
# Mesures manuelles d'un échantillon de validation, sans voir les valeurs de l'outil.
# Ensuite :  python -m modules.validate_hand --results <dossier du run> --hand <dossier de sortie>/validation_hand.csv
#
# Fichier d'échantillon : un CSV avec une ligne par énoncé et les colonnes
#   TOKEN_ID, SENTENCE_ID, SITE_ID, PITCH_FLOOR_HZ, PITCH_CEILING_HZ
#   (par ex. 64aab1tw_Q1, Q1, Biarritz, 143, 360 ; la plage est celle du locuteur, comme dans le run).
# Les sons sont trouvés par la règle de nommage PFC : 64aab1tw_Q1 -> 64aab1tw1.wav, ..._S4 -> ...tw4.wav.
#
# Pour chaque énoncé, le script
#   - ouvre le son avec un TextGrid NOUVEAU ET VIDE (jamais le TextGrid automatique), pour rester à l'aveugle :
#     tier 1 "word"   = le mot final en orthographe (par ex. Beaulieu),
#     tier 2 "phon"   = ses syllabes en transcription phonétique (par ex. bo | ljø),
#     tier 3 "phrase" = la phrase PFC sur tout le son, pour savoir ce qui est lu
#                       (texte PFC standard seulement, sans minutage et sans rien d'IntonaSphere) ;
#   - règle Pitch > Pitch settings sur la plage du locuteur (vérifiez-la dans l'éditeur) ;
#   - prend le DERNIER intervalle étiqueté du tier 2 comme syllabe finale ;
#   - vous fait saisir la F0 au début et à la fin de cette syllabe, noter une erreur d'octave
#     et juger le contour à l'oreille ;
#   - enregistre votre TextGrid sous <TOKEN_ID>_hand.TextGrid et ajoute une ligne à validation_hand.csv.
# Vous pouvez arrêter à tout moment ; la fois suivante, les énoncés déjà enregistrés sont sautés,
# et le TextGrid enregistré d'un énoncé est rouvert s'il existe.
#
# Les données ne changent pas avec la langue : colonnes, étiquettes de contour (fall, rise,
# plateau, rise-fall, fall-rise) et OCTAVE_ERROR (no / yes) sont les mêmes qu'en anglais.
# Notes : commencez la note par « ear: <étiquette>; track: <étiquette>; » (par ex. « ear: fall; track: fall; fin craquée »),
# pour que validate_hand compare l'oreille à votre lecture de la courbe et vérifie l'étiquette enregistrée.
# Avant la première utilisation, ouvrez un son dans Praat et activez Pitch > Show pitch dans l'éditeur.

form Échantillon de validation : mesures manuelles
    sentence Fichier_echantillon /chemin/vers/validation_sample.csv
    sentence Dossier_audio /chemin/vers/fichiers_wav
    sentence Dossier_de_sortie /chemin/vers/validation_hand
endform
sample_file$ = fichier_echantillon$
audio_folder$ = dossier_audio$
output_folder$ = dossier_de_sortie$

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

        # la phrase PFC et son mot final (texte standard, pour s'orienter seulement)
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
            # tier 3 "phrase" : la phrase sur tout le son (ajouté s'il manque)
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

            beginPause: "Énoncé " + string$ (i) + " sur " + string$ (n) + " :  " + token$ + "  (" + site$ + ")"
                comment: "Phrase : " + phrase$
                comment: "Mot final : " + final$
                comment: "0. Vérifiez que Pitch > Pitch settings est à " + string$ (floor) + " - " + string$ (ceiling) + " Hz (plage de ce locuteur)."
                comment: "1. Tier 1 (word) : marquez le début et la fin du mot FINAL (" + final$ + ") et tapez-le."
                comment: "2. Tier 2 (phon) : marquez chaque syllabe de ce mot et tapez sa transcription (par ex. bo | ljø)."
                comment: "   Le dernier intervalle étiqueté du tier 2 est pris comme syllabe finale."
                comment: "3. Cliquez sur la courbe de F0 au début et à la fin de la syllabe finale ; lisez la F0 en Hz."
                comment: "   Pas de F0 mesurable : tapez 0 et jugez le contour à l'oreille."
                comment: "Note : commencez par  ear: <étiquette>; track: <étiquette>;  puis le reste."
                comment: "N'ouvrez ni le TextGrid automatique ni les résultats d'IntonaSphere pour cet énoncé."
                real: "F0 initiale (Hz)", 0
                real: "F0 finale (Hz)", 0
                choice: "Erreur octave", 1
                    option: "non"
                    option: "oui"
                choice: "Contour", 1
                    option: "fall"
                    option: "rise"
                    option: "plateau"
                    option: "rise-fall"
                    option: "fall-rise"
                sentence: "Note", ""
            clicked = endPause: "Arrêter", "Passer", "Enregistrer et suivant", 3

            if clicked = 1
                removeObject: sound, tg
                removeObject: table
                exitScript: "Arrêt. Vos énoncés enregistrés sont dans " + results$
            elsif clicked = 3
                f0_start = f0_initiale
                f0_end = f0_finale
                octave_error$ = "no"
                if erreur_octave = 2
                    octave_error$ = "yes"
                endif
                selectObject: tg
                nTiers = Get number of tiers

                # tier 1 : dernier intervalle étiqueté = mot final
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

                # tier 2 : dernier intervalle étiqueté = syllabe finale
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
writeInfoLine: "Tous les énoncés sont faits. Résultats : ", results$
appendInfoLine: "Ensuite : python -m modules.validate_hand --results <dossier du run> --hand ", results$
