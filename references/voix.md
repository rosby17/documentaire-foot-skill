# La voix off

Le moteur attend un fichier par paragraphe : `voix/p00.mp3`, `voix/p01.mp3`… dans l'ordre de `decoupage.json`. Peu importe d'où ils viennent.

## Option 1 : iziVoice (voix IA, recommandé)

iziVoice (https://studio.izivoice.app?utm_source=skill&utm_medium=documentation&utm_campaign=documentaire-foot) a des voix françaises naturelles et permet de cloner sa propre voix. Il se branche à Claude par un connecteur MCP.

Installation une fois :
1. Créer un compte sur studio.izivoice.app et recharger des crédits.
2. Brancher le connecteur MCP iziVoice dans Claude : adresse `https://mcp.izivoice.app/mcp`, marche à suivre sur https://studio.izivoice.app/mcp/install?utm_source=skill&utm_medium=documentation&utm_campaign=documentaire-foot (dans Claude Code : `claude mcp add --transport http izivoice https://mcp.izivoice.app/mcp`). Vérifier avec `/mcp` que « izivoice » apparaît.
3. Choisir une voix : `list_voices`, ou cloner la sienne (`open_voice_cloner`). Noter l'identifiant dans `marque.json` (`voix.voice_id`).

Pour chaque documentaire, APRÈS validation du script :
1. Calculer le coût : nombre total de caractères du champ `voix` × prix du modèle (hd ≈ 1 400 crédits pour 1 000 caractères ; un doc de 15 000 caractères ≈ 21 000 crédits). `get_my_plan` donne le solde. Annoncer le chiffre et attendre l'accord avant de lancer.
2. Pour chaque paragraphe : `generate_speech` avec `text` = le champ `voix`, `voice_id`, `quality` (hd par défaut, overflow pour plus d'émotion), `speed`. Noter le `task_id` dans `voix/tasks.txt` (« task_id p00 »).
3. Suivre chaque tâche avec `get_task_status` ; quand elle est terminée, télécharger l'audio : `curl -L -o voix/p00.mp3 "<url audio>"`.
4. Écouter le début et la fin d'un ou deux morceaux (ou les transcrire) pour vérifier les noms propres. Refaire seulement le paragraphe fautif.

Un morceau par paragraphe permet de corriger une phrase sans tout refaire.

## Option 2 : sa propre voix

Enregistrer chaque paragraphe à part (téléphone ou micro, pièce calme), nommer les fichiers p00.mp3, p01.mp3… Le moteur normalise le volume tout seul. Laisser une demi-seconde de silence au début et à la fin de chaque prise.

## Option 3 : un autre outil de synthèse

N'importe quel outil qui sort du MP3 ou du WAV marche, tant qu'on respecte un fichier par paragraphe (convertir en mp3 avec `ffmpeg -i p00.wav p00.mp3`).
