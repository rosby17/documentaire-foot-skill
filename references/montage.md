# Montage : le style et la syntaxe de plan.json

## Le style en chiffres

Mesuré sur les documentaires foot qui marchent (ArmHistoires, puis Ballon Viral) :

- Environ 35 plans par minute. Un plan dure 0,8 à 2,2 s (médiane 1,3 s). 3,5 s au plus, sauf une citation d'interview. Le corps de la vidéo va aussi vite que l'intro.
- Au moins 70 % du temps en extraits vidéo qui bougent (matchs, buts, célébrations, entraînements, conférences, arrivée au club, supporters, stade). 20 % de photos au plus, gardées pour l'enfance et les archives. Le reste en cartes.
- Une fois par minute, une rafale : le même extrait recoupé en 4 à 6 morceaux de 0,2 s (même `video`, `ss` qui avance de 0,3 s).
- Coupe sèche partout. Un flash de lumière (`"eclair": true`) environ 2 fois par minute, juste avant un montant ou un nouveau chapitre.
- 8 à 12 cartes chiffre plein écran par vidéo, sans légende : la voix dit ce que c'est. Première carte avant 15 s.
- Environ 1 carte phrase par minute (2 ou 3 dans la première minute) : 2 à 6 mots que la voix prononce.
- Ouverture : une carte phrase très courte, puis 12 s de plans de match très découpés, une carte chiffre avant 15 s.
- Couper sur l'action (frappe, célébration) et sur les mots forts de la voix.
- Jamais plus de 2 photos de suite ; une photo a toujours un mouvement (le moteur le fait seul).
- Les extraits sont étalonnés automatiquement (contraste, saturation, netteté). Pas de bandes noires : une vidéo verticale est posée sur un fond flou.

## plan.json

Une liste de scènes, une scène par paragraphe de `decoupage.json` (même nombre, même ordre). Chaque scène est une liste de plans. Le moteur cale chaque scène sur la durée de sa voix : les extraits et les cartes courtes gardent leur durée, les photos se partagent le reste (`"poids"` pour en favoriser une).

```json
[
  [
    {"carte": "phrase", "texte": "OKAY..."},
    {"video": "sources/videos/but-finale.mp4", "ss": 2.0, "duree": 1.4},
    {"video": "sources/videos/but-finale.mp4", "ss": 4.1, "duree": 1.1, "eclair": true},
    {"carte": "nombre", "valeur": "18", "style": "blanc"},
    {"video": "sources/videos/celebration.mp4", "ss": 0.5, "duree": 1.6,
     "legende": ["27 septembre 2026", "Oslo"]}
  ],
  [
    {"img": "sources/photos/enfance.jpg", "fx": 0.5, "fy": 0.35},
    {"video": "sources/videos/entrainement.mp4", "ss": 3, "duree": 1.8,
     "stat": {"type": "compteur", "valeur": 105, "suffixe": " M€", "texte": "payés par le Barça"}}
  ]
]
```

### Les briques

| Brique | Syntaxe | Usage |
|---|---|---|
| Extrait | `{"video", "ss", "duree"}` | `ss` = début dans le fichier. Options : `"vitesse": 0.75` (ralenti), `"recadre": [1.2, 0.5, 0.5]` (zoom pour cacher un logo de chaîne) |
| Photo | `{"img", "fx", "fy", "poids"}` | `fx`/`fy` = point à garder au centre (0 à 1). `"mouvement": "in"/"out"/"gauche"/"droite"` sinon tiré au hasard |
| Carte chiffre | `{"carte": "nombre", "valeur": "04", "style": "compte"}` | styles : `compte` (contour, pour compter), `blanc` (âge, matchs), `montant` (« 105.000.000 € »), `or` (gros transfert), `unite` (« 36,65 km/h ») |
| Carte phrase | `{"carte": "phrase", "texte": "IL RENTRE ET IL FAIT TOUT"}` | mot surligné qui avance avec la voix ; `"couleur": "bleu"` possible |
| Carte titre | `{"carte": "titre", "texte": "...", "sur": "..."}` | rare : changement de grande époque |
| Carte citation | `{"carte": "citation", "texte": "...", "auteur": "..."}` | citation vérifiée seulement |
| Stat sur extrait | `"stat": {...}` sur un extrait ou une photo | `compteur` (`valeur`, `suffixe`, `texte`), `pourcentage`, `barres` (`texte`, `lignes`: [["2023-24", 6], ...]), `fiche` (`titre`, `lignes`) ; `"debut"` pour décaler |
| Légende | `"legende": ["SURTITRE", "texte"]` | date et lieu, en bas à gauche |
| Flash | `"eclair": true` | sur le plan qui précède un montant ou un chapitre |
| Texte posé | `"texte": {"chiffre": "146", "texte": "buts"}` ou `{"titre": "Oslo", "sur": "27 septembre 2026"}` | variante douce de la carte, sur l'image |

Une carte peut porter `"img"` : la photo sert alors de fond flouté.

Pour un long documentaire, écrire plan.json à la main est fastidieux : écrire plutôt un petit `faire_plan.py` dans le dossier du doc, qui lit `sources/videos/` et `decoupage.json` et génère la liste (rafales, rotation des extraits d'une même scène, cartes aux bons endroits).

## config.json

```json
{"sortie": "doc-01-hakimi.mp4",
 "musique": [["../musique/calme.mp3", 0], ["../musique/epique.mp3", 182.5]],
 "qr": [[312.5, 24]],
 "photos_ok": false}
```

- `musique` : chaque morceau démarre à la seconde donnée et tourne en boucle jusqu'au suivant, à -21 dB sous la voix. Changer d'ambiance avec les scènes (calme pour l'enfance, montée pour les titres, grave pour les drames). Les débuts de scène sont dans `timing.json` (`debuts`) après l'étape `voix`. Musique libre de droits seulement (Bibliothèque audio YouTube, Pixabay Music).
- `qr` : plages où la carte QR de `marque.json` s'affiche (en plus des 20 dernières secondes), par exemple pendant la pause promo.
- `photos_ok` : le rendu est refusé sous 50 % de vidéo ; mettre `true` seulement si c'est voulu (sujet ancien sans images).

## marque.json (dossier de la chaîne)

```json
{"nom": "Ma Chaîne", "logo": "identite/logo-blanc.png", "qr": "identite/carte-qr.png",
 "couleur": "#E74D1B", "voix": {"fournisseur": "izivoice", "voice_id": "...", "qualite": "hd", "vitesse": 1.0}}
```

Le logo (PNG blanc transparent) est posé en haut à droite pendant toute la vidéo. Le QR est facultatif. `couleur` = accent des cartes et légendes.

## Commandes (depuis le dossier du documentaire)

```bash
PY=~/.claude/skills/documentaire-foot/.venv/bin/python
M=~/.claude/skills/documentaire-foot/scripts/documentaire.py
$PY $M voix        # assemble voix/p00.mp3, p01.mp3... à -16 LUFS -> timing.json
$PY $M plans       # calcule les durées, affiche la part de vidéo et les alertes
$PY $M image 12    # controle-12.jpg : image du milieu du plan 12, à regarder
$PY $M apercu 40   # apercu.mp4 : les 40 premières secondes, images + voix
$PY $M rendu       # vidéo finale 1920x1080
```

Le rendu garde chaque plan en cache dans `build/seg/` : après une correction, seuls les plans modifiés sont refaits. Supprimer `build/` une fois la vidéo validée (plusieurs Go).

## Contrôle avant de dire que c'est fini

- Corriger toutes les lignes ATTENTION de `plans`.
- Regarder 8 à 10 images de contrôle : cartes, légendes, extraits basse définition, plans avec logo de chaîne TV ou sous-titres étrangers (à recadrer ou remplacer).
- Après le rendu : durée = voix + 1,5 s, 1920x1080, son vers -16 LUFS. Faire une planche de 12 images et la regarder :
  `ffmpeg -i video.mp4 -vf "fps=12/DUREE,scale=480:-1,tile=4x3" -frames:v 1 planche.jpg`
