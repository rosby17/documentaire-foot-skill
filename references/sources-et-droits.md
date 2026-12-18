# Récolter les images, et les risques de droits

## Extraits vidéo

Écrire `sources/extraits-demandes.json` : au moins 50 entrées pour 12 minutes (2 ou 3 par scène, plus des b-rolls génériques : stade de nuit, foule, ballon, vestiaire, tunnel).

```json
[
  {"nom": "hakimi-psg-presentation", "recherche": "Hakimi présentation PSG 2021", "duree": 12},
  {"nom": "hakimi-panenka-espagne", "recherche": "Hakimi panenka Espagne Maroc 2022 tirs au but", "debut": 30, "duree": 10},
  {"nom": "stade-nuit", "recherche": "stadium night crowd b-roll", "generique": true}
]
```

Puis : `$PY scripts/extraits.py <dossier du doc>`. Il cherche sur YouTube puis Dailymotion, coupe 6 à 15 s, retire le son, et note chaque extrait dans `sources/CATALOGUE.md`. Ce qui n'a pas marché garde `"a_refaire": true` : changer la recherche (souvent en anglais, ou en espagnol, portugais, arabe selon le joueur) ou donner une `url` précise, puis relancer.

Ensuite, regarder chaque extrait sur une planche avant de l'utiliser :
`ffmpeg -i sources/videos/x.mp4 -vf "fps=1,scale=320:-1,tile=5x2" -frames:v 1 planche-x.jpg`
Écarter ceux qui ont des sous-titres étrangers ou de gros bandeaux incrustés, ou les recadrer (`"recadre"` dans plan.json).

Si YouTube répond « Sign in to confirm you're not a bot », attendre, ou passer par Dailymotion et des `url` directes.

## Photos

Seulement quand aucun extrait n'existe (enfance, archives). Wikimedia Commons d'abord (noter l'auteur et la licence pour les crédits), sinon photos de presse. Dans `sources/photos/`.

## Les risques (à lire une fois, honnêtement)

- Les images de match appartiennent aux ligues et aux diffuseurs. Une vidéo qui en contient peut recevoir une revendication Content ID (la monétisation part au détenteur) ou, plus rarement, un avertissement pour atteinte aux droits d'auteur. Trois avertissements ferment la chaîne.
- Ce qui réduit le risque, sans le supprimer : extraits très courts (1 à 2 s dans le montage), toujours muets sous une narration originale, montés avec des cartes et des stats (vrai travail de transformation), reportages et vidéos de fans plutôt que les résumés officiels de la ligue, de l'UEFA, de la FIFA ou des diffuseurs (les plus surveillés).
- Télécharger depuis YouTube va contre ses conditions d'utilisation. Garder les extraits pour le montage, ne jamais les republier tels quels.
- Ne jamais copier le montage, les images ou les miniatures d'une autre chaîne : on reprend la mécanique du style, pas les fichiers.
- Musique : libre de droits seulement, sinon la vidéo est revendiquée tout de suite.

Si une vidéo est revendiquée : lire la revendication dans YouTube Studio, et le plus souvent « couper le segment » ou remplacer l'extrait en cause, puis refaire le rendu (le cache rend la correction rapide).
