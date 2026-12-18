# Miniature et publication

## Le gabarit de miniature

Il ne change jamais : c'est lui qui fait reconnaître la chaîne dans le fil.

- Une VRAIE photo du joueur (photo de presse), détourée, tête et épaules en très gros plan sur la moitié gauche. Expression nette : regard dur, sourire en coin, air surpris.
- Halo rouge collé à la silhouette, fond noir et rouge enfumé, sans décor.
- À droite, 3 lignes de texte énorme en capitales : les 2 premières en blanc, la dernière (le mot qui frappe) en rouge.
- Le texte est un ressenti, jamais le titre : « ILS ME CROYAIENT FINI », « IL NOUS A TOUS SURPRIS », « PERSONNE N'Y CROYAIT », « ILS L'ONT TOUS LÂCHÉ ». Beaucoup de « ils » et de première personne.

## Fabrication

1. Trouver une photo nette du joueur, visage bien éclairé, en haute définition. La mettre dans `miniature/`.
2. Détourer :
   - Mac : `swift ~/.claude/skills/documentaire-foot/scripts/detourer.swift miniature/photo.jpg miniature/detoure.png`
   - Windows ou Linux : ajouter `--detourer` à l'étape suivante (après `pip install "rembg[cpu]"` dans le venv).
3. Composer :
```bash
$PY ~/.claude/skills/documentaire-foot/scripts/miniature.py --photo miniature/detoure.png \
   --texte "ILS ME|CROYAIENT|FINI" --sortie miniature/miniature.jpg
```
Réglages : `--zoom 1.1` (plus gros), `--x 0.22` (plus à gauche), `--y 0.05` (plus bas), `--rouge 2` (autre ligne en rouge), `--graine 3` (autre fumée), `--logo chemin.png`.
4. Regarder l'image, vérifier l'orthographe, ajuster. 1280x720, moins de 2 Mo.

## publication.md

- Titre : 70 caractères au plus, narratif (« L'histoire d'Achraf Hakimi : le fils d'une femme de ménage devenu Lion de Paris »).
- Description : 2 ou 3 phrases d'accroche, les chapitres (horodatages tirés de `timing.json`, débuts de scène, le premier à 00:00), les sources principales, les crédits des photos Commons, la musique.
- Mots-clés.
- Commentaire épinglé = la question de fin du script.
- Texte de la miniature.

Rien n'est publié sans que le propriétaire de la chaîne ait regardé la vidéo en entier.
