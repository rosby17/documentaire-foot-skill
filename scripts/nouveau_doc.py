#!/usr/bin/env python3
"""Crée le dossier d'un nouveau documentaire dans le dossier de la chaîne.

Usage : python nouveau_doc.py <dossier de la chaîne> <slug>
  ex.   python nouveau_doc.py ~/Videos/MaChaine hakimi-femme-de-menage

Crée aussi, la première fois, <chaîne>/marque.json (nom, logo, QR, couleur, voix) à remplir,
et les dossiers <chaîne>/identite/ et <chaîne>/musique/.
"""
import json, os, re, sys

if len(sys.argv) != 3:
    sys.exit(__doc__)
chaine = os.path.abspath(os.path.expanduser(sys.argv[1]))
slug = re.sub(r"[^a-z0-9-]+", "-", sys.argv[2].lower()).strip("-")
os.makedirs(os.path.join(chaine, "identite"), exist_ok=True)
os.makedirs(os.path.join(chaine, "musique"), exist_ok=True)

mq = os.path.join(chaine, "marque.json")
if not os.path.exists(mq):
    json.dump({
        "nom": os.path.basename(chaine),
        "logo": "identite/logo-blanc.png",
        "qr": "",
        "couleur": "#E74D1B",
        "voix": {"fournisseur": "izivoice", "voice_id": "", "qualite": "hd", "vitesse": 1.0},
        "langue": "fr",
    }, open(mq, "w"), ensure_ascii=False, indent=1)
    print("à remplir :", mq)

num = 1 + sum(1 for d in os.listdir(chaine) if re.match(r"doc-\d+", d))
doc = os.path.join(chaine, f"doc-{num:02d}-{slug}")
for d in ("voix", "sources/videos", "sources/photos", "miniature"):
    os.makedirs(os.path.join(doc, d), exist_ok=True)
fichiers = {
    "recherche.md": "# Recherche\n\nUn fait = une ligne, avec au moins deux sources (nom du média + lien).\n",
    "SCRIPT.md": "# Script\n\n",
    "decoupage.json": {"paragraphes": []},
    "plan.json": [],
    "config.json": {"sortie": f"doc-{num:02d}-{slug}.mp4", "musique": [], "qr": []},
    "statut.json": {"etat": "recherche", "valide": False},
    "sources/extraits-demandes.json": [],
    "sources/CATALOGUE.md": "# Catalogue des sources (url, chaîne, minutage, risque)\n\n",
    "publication.md": "## Titre\n\n## Description\n\n## Chapitres\n\n## Mots-clés\n\n## Commentaire épinglé\n",
}
for nom, contenu in fichiers.items():
    f = os.path.join(doc, nom)
    if not os.path.exists(f):
        with open(f, "w") as h:
            h.write(contenu if isinstance(contenu, str) else json.dumps(contenu, ensure_ascii=False, indent=1))
print(doc)
