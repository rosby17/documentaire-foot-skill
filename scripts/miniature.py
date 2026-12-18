#!/usr/bin/env python3
"""Miniature de documentaire foot (style Ballon Viral / ArmHistoires).

Recette : vraie photo du joueur détourée, gros plan à gauche, halo rouge autour de la silhouette,
fond noir et rouge enfumé, 3 lignes de texte énorme à droite (blanc, blanc, MOT CLÉ en rouge),
petit logo blanc en haut à gauche. 1280x720, JPEG de moins de 2 Mo (limite de l'API YouTube).

Usage :
  python miniature.py --photo joueur-detoure.png --texte "ILS ME|CROYAIENT|FINI" --sortie miniature.jpg
Options :
  --zoom 1.0        agrandit ou réduit le joueur (1.0 = la tête et les épaules remplissent la moitié gauche)
  --x 0.25 --y 0.0  position du centre du joueur (fraction de la largeur) et décalage vertical (fraction de la hauteur)
  --rouge N         numéro (1 à 3) de la ligne en rouge, par défaut la dernière
  --graine 7        change la forme de la fumée
  --logo chemin    petit logo blanc en haut à gauche (sinon celui de marque.json du dossier courant ou parent)
Le détourage se fait avant (Mac : `swift detourer.swift photo.jpg sortie.png`, voir le même dossier),
ou avec --detourer (rembg, à installer : pip install "rembg[cpu]", marche aussi sous Windows et Linux).
"""
import argparse
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance, ImageChops

ICI = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720
ROUGE = (255, 28, 24)
POLICES = [
    os.path.join(os.path.dirname(ICI), "assets", "polices", "LilitaOne-Regular.ttf"),
    os.path.expanduser("~/Library/Fonts/LilitaOne-Regular.ttf"),
    "/usr/share/fonts/truetype/lilita/LilitaOne-Regular.ttf",
]


def police(taille, chemin=None):
    for p in ([chemin] if chemin else []) + POLICES:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, taille)
    raise SystemExit("Police introuvable : LilitaOne-Regular.ttf manque dans assets/polices/")


def fumee(graine):
    """Fond noir avec des volutes rouges (bruit multi-échelle)."""
    rng = np.random.default_rng(graine)
    acc = np.zeros((H, W), np.float32)
    for taille, poids in ((4, 0.5), (8, 0.3), (16, 0.15), (40, 0.05)):
        petit = rng.random((max(2, H * taille // W), taille)).astype(np.float32)
        im = Image.fromarray((petit * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        acc += np.asarray(im, np.float32) / 255 * poids
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    acc = np.clip((acc - 0.35) * 1.8, 0, 1) ** 1.6
    # plus sombre au centre-droit (sous le texte), plus vif vers les bords et derrière le joueur
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    lum = 0.55 + 0.45 * np.clip(np.abs(xx / W - 0.62) * 2.2, 0, 1)
    v = acc * lum
    fond = np.zeros((H, W, 3), np.float32)
    fond[..., 0] = 16 + v * 200
    fond[..., 1] = 2 + v * 18
    fond[..., 2] = 2 + v * 10
    # vignettage
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    fond *= np.clip(1.15 - 0.45 * d, 0.35, 1)[..., None]
    return Image.fromarray(np.clip(fond, 0, 255).astype(np.uint8))


def lueur(alpha, rayon, force, couleur):
    """Halo coloré à partir du masque alpha (L)."""
    g = alpha.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(rayon))
    g = g.point(lambda p: min(255, int(p * force)))
    calque = Image.new("RGBA", alpha.size, couleur + (0,))
    calque.putalpha(g)
    return calque


def placer_joueur(photo, zoom, cx, dy):
    im = Image.open(photo).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    # largeur visée : les épaules remplissent environ 52 % de la largeur
    cible = int(W * 0.52 * zoom)
    k = cible / im.width
    im = im.resize((cible, int(im.height * k)), Image.LANCZOS)
    # retouche : contraste, un peu moins de saturation, teinte chaude
    rgb = im.convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.18)
    rgb = ImageEnhance.Color(rgb).enhance(0.92)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.4)
    r, g, b = rgb.split()
    rgb = Image.merge("RGB", (r.point(lambda p: min(255, int(p * 1.06))), g, b.point(lambda p: int(p * 0.94))))
    # masque net : rembg laisse des zones à demi transparentes (col blanc qui rosit sur le halo)
    alpha = im.getchannel("A").point(lambda p: 255 if p > 100 else 0).filter(ImageFilter.GaussianBlur(1.2))
    calque = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    masque = Image.new("L", (W, H), 0)
    x = int(W * cx - im.width / 2)
    y = int(H * (0.04 + dy))
    calque.paste(rgb, (x, y), alpha)
    masque.paste(alpha, (x, y))
    calque.putalpha(masque)
    return calque, masque


def liseré(masque):
    """Lumière rouge sur le bord de la silhouette (contre-jour)."""
    interieur = masque.filter(ImageFilter.MinFilter(13)).filter(ImageFilter.GaussianBlur(6))
    bord = ImageChops.subtract(masque, interieur).filter(ImageFilter.GaussianBlur(2))
    bord = bord.point(lambda p: min(255, int(p * 1.5)))
    c = Image.new("RGBA", masque.size, (255, 60, 40, 0))
    c.putalpha(bord)
    return c


def texte(fond, lignes, rouge, chemin_police=None):
    zone_x0, zone_x1 = int(W * 0.50), int(W * 0.975)
    larg = zone_x1 - zone_x0
    rendus = []
    for i, ligne in enumerate(lignes):
        est_rouge = (i == rouge)
        haut_max = 190 if est_rouge else 130
        t = haut_max
        while t > 20:
            f = police(t, chemin_police)
            bb = f.getbbox(ligne)
            if bb[2] - bb[0] <= larg * (1.0 if est_rouge else 0.96):
                break
            t -= 2
        rendus.append((ligne, f, est_rouge))
    hauteurs = [f.getbbox(l)[3] - f.getbbox(l)[1] for l, f, _ in rendus]
    ecart = 14
    total = sum(hauteurs) + ecart * (len(rendus) - 1)
    y = (H - total) // 2 - 6
    ombre = Image.new("L", (W, H), 0)
    dessin_o = ImageDraw.Draw(ombre)
    couche = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(couche)
    for (ligne, f, est_rouge), h in zip(rendus, hauteurs):
        bb = f.getbbox(ligne)
        x = zone_x0 + (larg - (bb[2] - bb[0])) // 2 - bb[0]
        yy = y - bb[1]
        dessin_o.text((x, yy), ligne, font=f, fill=255, stroke_width=10, stroke_fill=255)
        couleur = ROUGE if est_rouge else (255, 255, 255)
        d.text((x, yy), ligne, font=f, fill=couleur, stroke_width=3, stroke_fill=(20, 0, 0))
        y += h + ecart
    noir = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    noir.putalpha(ombre.filter(ImageFilter.GaussianBlur(14)).point(lambda p: int(p * 0.9)))
    fond.alpha_composite(noir)
    fond.alpha_composite(couche)


def chemin_logo():
    import json
    for d in (os.getcwd(), os.path.dirname(os.getcwd())):
        f = os.path.join(d, "marque.json")
        if os.path.exists(f):
            m = json.load(open(f))
            if m.get("logo"):
                return os.path.join(d, m["logo"])
    return None


def logo(fond, p=None):
    p = p or chemin_logo()
    if not p or not os.path.exists(p):
        return
    lg = Image.open(p).convert("RGBA")
    lg.thumbnail((64, 64), Image.LANCZOS)
    fond.alpha_composite(lg, (26, 22))


def faire(photo, lignes, sortie, zoom=1.0, cx=0.25, dy=0.0, rouge=None, graine=7, chemin_police=None, chemin_lg=None):
    fond = fumee(graine).convert("RGBA")
    joueur, masque = placer_joueur(photo, zoom, cx, dy)
    fond.alpha_composite(lueur(masque, 60, 1.5, (210, 0, 0)))
    fond.alpha_composite(lueur(masque, 16, 1.05, (255, 30, 15)))
    fond.alpha_composite(joueur)
    fond.alpha_composite(liseré(masque))
    texte(fond, lignes, len(lignes) - 1 if rouge is None else rouge - 1, chemin_police)
    logo(fond, chemin_lg)
    img = fond.convert("RGB")
    q = 92
    while True:
        img.save(sortie, "JPEG", quality=q, optimize=True, progressive=True)
        if os.path.getsize(sortie) < 1_900_000 or q <= 60:
            break
        q -= 6
    return sortie


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo", required=True)
    ap.add_argument("--texte", required=True, help="lignes séparées par |, ex. 'ILS ME|CROYAIENT|FINI'")
    ap.add_argument("--sortie", required=True)
    ap.add_argument("--zoom", type=float, default=1.0)
    ap.add_argument("--x", type=float, default=0.25)
    ap.add_argument("--y", type=float, default=0.0)
    ap.add_argument("--rouge", type=int)
    ap.add_argument("--graine", type=int, default=7)
    ap.add_argument("--police")
    ap.add_argument("--logo")
    ap.add_argument("--detourer", action="store_true", help="détoure --photo avec rembg avant")
    a = ap.parse_args()
    photo = a.photo
    if a.detourer:
        from rembg import remove, new_session  # pip install "rembg[cpu]"
        photo = a.sortie + ".detoure.png"
        remove(Image.open(a.photo), session=new_session("isnet-general-use")).save(photo)
    print(faire(photo, [l.strip().upper() for l in a.texte.split("|")], a.sortie, a.zoom, a.x, a.y, a.rouge,
                a.graine, a.police, a.logo))
