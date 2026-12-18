# Sujet, recherche et script

## Choisir le sujet

Une star ou une histoire que tout le public connaît, avec un vrai fil dramatique : ascension, chute, trahison, revanche, adieu. Un sujet de 1998 marche autant qu'un sujet de la semaine s'il a un vrai potentiel viral. Exemples : le parcours d'Achraf Hakimi, Zidane et le coup de tête de 2006, la chute de Ronaldinho, Drogba et la paix en Côte d'Ivoire, Mbappé de Bondy au Real, la finale de 1999.

Tenir un registre des sujets faits (`<chaîne>/sujets.md`) pour ne jamais refaire le même.

Titres qui marchent : « L'histoire de… », « Le jour où… », « Comment ce joueur… », « Pourquoi… ». Le titre porte l'histoire, la miniature porte l'émotion.

## Recherche

- Au moins deux sources sérieuses pour chaque chiffre, date et citation (L'Équipe, BBC, ESPN, Reuters, AFP, UEFA, FIFA, journaux du pays du joueur). Ce qui n'a qu'une source sort du script. Aucun chiffre inventé, aucune citation reconstruite.
- Tout va dans `recherche.md` : un fait, ses sources, leurs liens.

## Script (12 à 16 minutes de voix, environ 13 000 à 18 000 caractères)

- Récit au présent de narration, phrases courtes, ton grave et vivant. On raconte, on ne fait pas un journal d'actu.
- Ouverture par le moment le plus fort (« 27 septembre 2026. Oslo. Sur le banc, un homme de 41 ans attend. »), puis « pour comprendre, il faut revenir très loin en arrière ».
- Un paragraphe = une scène de 20 à 60 s de voix.
- Des fils qui relient le début et la fin : « Retenez ce nom », « Gardez cette image ».
- Une seule pause promo (4 à 6 lignes), vers le tiers de la vidéo, si la chaîne a quelque chose à présenter (site, produit, autre vidéo). Jamais au début, jamais de fausse urgence.
- Fin : une question sincère au public pour les commentaires. Pas d'appel à l'abonnement dans le corps du script.
- Aucun titre de partie, aucune balise : seulement ce qui se lit à voix haute.
- Écrire simple et humain : pas de tirets longs, pas de formules creuses (« plongeons dans », « dans un monde où »), pas de tournures « ce n'est pas X, c'est Y » à répétition.

## Les deux fichiers

`SCRIPT.md` : lisible, avec entre crochets les images voulues pour chaque scène (« [Hakimi enfant à Getafe, photos d'archives] »). C'est lui qu'on montre pour validation.

`decoupage.json` : ce que le moteur lit.

```json
{"paragraphes": [
  {"scene": "Ouverture Oslo", "texte": "Le texte tel qu'on l'affiche.",
   "voix": "Le texte tel qu'on le fait lire : scores, ordinaux et montants en toutes lettres (deux à un, cent cinq millions d'euros)."}
]}
```

Le champ `voix` sert à la synthèse vocale : les chiffres écrits en lettres évitent les mauvaises lectures (« 2-1 » lu « deux tiret un »). Noms étrangers difficiles : les écrire comme ils se prononcent dans `voix` seulement.

## Validation avant la voix (obligatoire)

La voix coûte de l'argent (ou du temps si on l'enregistre). Toujours montrer le script complet et attendre un « ok » avant de générer la moindre voix. Noter `"valide": true` dans `statut.json` une fois validé.
