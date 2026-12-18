# Skill « documentaire-foot » pour Claude Code

Ce skill apprend à Claude à faire des documentaires foot pour YouTube dans le style Ballon Viral : il cherche le sujet et les sources, écrit le script, fait la voix, récolte les extraits vidéo, monte, fait le rendu et la miniature.

## Ce qu'il faut

- Un abonnement Claude Pro (ou plus) et **Claude Code** : l'application Claude pour ordinateur (onglet Code) ou la commande `claude` dans le terminal. Le skill ne marche pas dans le simple chat de claude.ai, car il a besoin de lancer ffmpeg et Python sur ton ordinateur.
- Un Mac ou un PC Linux. Sous Windows, installer WSL (Ubuntu) et Claude Code dedans.
- 20 Go libres au moins (extraits et rendus).
- Pour la voix : un compte iziVoice (voix IA, payant à l'usage) ou ta propre voix enregistrée.

## Installation

1. Copier le skill dans le dossier des skills de Claude (tu dois obtenir `~/.claude/skills/documentaire-foot/SKILL.md`) :
   ```bash
   git clone https://github.com/rosby17/documentaire-foot-skill.git ~/.claude/skills/documentaire-foot
   ```
   Sans git : bouton vert « Code » puis « Download ZIP » sur cette page, décompresser, et renommer le dossier en `documentaire-foot` dans `~/.claude/skills/`.
   Pour les mises à jour : `git -C ~/.claude/skills/documentaire-foot pull`.
2. Ouvrir Claude Code dans le dossier où tu veux ranger ta chaîne et écrire :
   « Installe le skill documentaire-foot et prépare ma chaîne <nom> ».
   Claude lance l'installation (ffmpeg, Python, yt-dlp) et crée la fiche de ta marque.
3. Mettre ton logo (PNG blanc sur fond transparent) dans `identite/logo-blanc.png` et quelques musiques libres de droits dans `musique/`.

## Utilisation

Écris simplement : « Fais-moi un documentaire sur l'histoire de Victor Osimhen ». Claude propose, cherche, écrit le script et te le montre. Il ne fait rien de payant sans ton accord. À chaque étape tu peux reprendre plus tard : « on reprend le doc Osimhen ».

Une vidéo de 12 minutes demande en général 2 à 4 heures, surtout de l'attente (téléchargements, rendu).

## Attention aux droits

Les images de match appartiennent aux ligues et aux diffuseurs : une vidéo peut être revendiquée ou recevoir un avertissement. Lis `references/sources-et-droits.md` avant de publier.

Polices incluses sous licence SIL Open Font License (Inter, Anton, Montserrat, Michroma, Lilita One) : voir `assets/polices/LICENCES.md`.
