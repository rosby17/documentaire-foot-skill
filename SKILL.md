---
name: documentaire-foot
description: Fabrique de A à Z un documentaire football pour YouTube dans le style Ballon Viral / ArmHistoires (« L'histoire d'Achraf Hakimi… ») : choix du sujet, recherche sourcée, script narratif de 12 à 16 minutes, voix off (iziVoice, sa propre voix ou autre), récolte automatique des extraits vidéo (yt-dlp, YouTube puis Dailymotion), montage nerveux par un moteur Python + ffmpeg (35 plans par minute, cartes chiffre, cartes phrase karaoké, stats animées, flashs, étalonnage), rendu 1080p, miniature halo rouge avec texte énorme, et fiche de publication. Utilise-le dès qu'on parle de documentaire foot, vidéo sur l'histoire ou le parcours d'un joueur, « monte-moi une vidéo comme Ballon Viral », vidéo de chaîne foot faceless, récolter des b-rolls de foot, ou miniature de chaîne foot.
---

# Documentaire foot (style Ballon Viral)

Ce skill fabrique des documentaires football narratifs pour YouTube : une voix qui raconte une histoire (ascension, chute, revanche), posée sur des extraits vidéo très découpés, des chiffres plein écran et des phrases-chocs animées. Exemple de rendu : https://www.youtube.com/watch?v=l0yzLSGRpH0 (Ballon Viral, l'histoire d'Achraf Hakimi).

Tout se fait sur l'ordinateur de l'utilisateur avec Claude Code : Python, ffmpeg et yt-dlp font le travail lourd, Claude écrit, cherche, assemble et vérifie.

## Première utilisation : installer

1. Vérifier que le skill est dans `~/.claude/skills/documentaire-foot/` (sinon, voir LISEZ-MOI.md).
2. Lancer `bash ~/.claude/skills/documentaire-foot/scripts/installer.sh`. Il installe ffmpeg si besoin (Homebrew sur Mac) et crée `.venv` avec Pillow, numpy et yt-dlp. Sous Windows : passer par WSL (Ubuntu), puis `sudo apt install ffmpeg python3-venv`.
3. Dans la suite, `PY=~/.claude/skills/documentaire-foot/.venv/bin/python` et `S=~/.claude/skills/documentaire-foot/scripts`.
4. Demander à l'utilisateur le dossier de sa chaîne et son nom, puis créer le premier documentaire : `$PY $S/nouveau_doc.py <dossier chaîne> <slug>`. Remplir avec lui `marque.json` (nom, couleur, logo blanc PNG dans `identite/`, QR facultatif, voix). Lui demander de mettre 5 à 10 musiques libres de droits dans `<chaîne>/musique/` (Bibliothèque audio YouTube : calmes, épiques, graves).

## Le parcours d'un documentaire

Chaque étape a sa fiche dans `references/` : la lire au moment de l'étape, pas avant.

1. **Sujet** : proposer 3 à 5 sujets avec leur fil dramatique, l'utilisateur choisit. Créer le dossier avec `nouveau_doc.py`. → `references/script.md`
2. **Recherche** : chercher sur le web, deux sources pour chaque fait, tout dans `recherche.md`. → `references/script.md`
3. **Script** : écrire `SCRIPT.md` et `decoupage.json` (un paragraphe = une scène). → `references/script.md`
4. **Validation** : montrer le script complet dans le chat et attendre un « ok » explicite. Rien d'autre avant.
5. **Voix** : annoncer le coût, attendre l'accord, générer un fichier par paragraphe dans `voix/`. → `references/voix.md`
6. **Images** : écrire `sources/extraits-demandes.json` (50 extraits ou plus), lancer `$PY $S/extraits.py <doc>`, compléter, regarder les planches. Photos seulement pour l'enfance et les archives. → `references/sources-et-droits.md`
7. **Montage** : depuis le dossier du doc, `$PY $S/documentaire.py voix`, puis écrire `plan.json` et `config.json` (musiques calées sur `timing.json`), puis `documentaire.py plans` jusqu'à zéro alerte, `image N` sur une dizaine de plans à regarder, `apercu 40` à montrer à l'utilisateur. → `references/montage.md`
8. **Rendu** : `documentaire.py rendu` (5 à 30 min selon la machine ; le lancer en arrière-plan), puis contrôle (durée, planche de 12 images). → `references/montage.md`
9. **Miniature** : photo détourée + 3 lignes. → `references/miniature-publication.md`
10. **Publication** : écrire `publication.md` (titre, description, chapitres, sources, crédits, commentaire épinglé). L'utilisateur publie lui-même après avoir regardé la vidéo.

Mettre à jour `statut.json` (`etat` : recherche, script-a-valider, voix, images, montage, rendu, fini) à chaque étape, pour pouvoir reprendre une autre fois avec « on reprend le doc Hakimi ».

## Règles qui ne bougent pas

- Aucun fait, chiffre ou citation sans deux sources. Dans le doute, on retire.
- Jamais de voix générée avant la validation du script, jamais de dépense sans annoncer le montant et recevoir un accord.
- Au moins 70 % de vidéo dans le montage : un documentaire en photos fixes ressemble à un diaporama et ne retient personne. Le moteur refuse le rendu sous 50 %.
- On reprend la mécanique du style, jamais les fichiers d'une autre chaîne (images, montages, miniatures).
- Musique libre de droits uniquement. Prévenir l'utilisateur une fois des risques de revendication liés aux images de match (`references/sources-et-droits.md`).
- Regarder les images (contrôles, planches, miniature) avant de dire que c'est bon. Ne pas annoncer « terminé » sur la seule foi d'une commande qui ne plante pas.

## Dépannage rapide

- `voix manquante : voix/pNN.mp3` : un morceau manque ou est mal nommé.
- `plan.json : X scènes, voix : Y` : plan.json doit avoir autant de scènes que decoupage.json.
- `REFUS : NN % de vidéo` : ajouter des extraits, ou `"photos_ok": true` si c'est voulu.
- yt-dlp échoue partout : `$PY -m pip install -U yt-dlp` (YouTube change souvent).
- Rendu trop lent : tester d'abord avec `apercu`, fermer les autres applications ; le cache `build/seg/` évite de tout refaire.
- Disque plein : supprimer `build/` des documentaires terminés.
