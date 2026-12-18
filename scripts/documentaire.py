"""Moteur de montage de documentaires foot (style Ballon Viral / ArmHistoires).
Récit en images réelles : extraits vidéo muets (2 à 3 s pour les matchs), photos en mouvement lent,
cartes sobres (lieu et date, chiffre, citation, titre), coupes franches dans une scène, fondu au noir
entre deux scènes, petit logo, QR code du site quand la voix le cite et pendant les 20 dernières secondes.

Dossier du documentaire :
  decoupage.json  {"paragraphes": [{"texte", "voix"}...]}   (un paragraphe = une scène)
  voix/pNN.mp3    un morceau de voix par paragraphe (iziVoice)
  plan.json       une liste de plans par paragraphe :
     {"video": "sources/videos/x.mp4", "ss": 12.0, "duree": 2.5}       extrait (muet), durée fixe
     {"img": "sources/photos/x.jpg", "fx": .5, "fy": .35, "poids": 1}  photo, mouvement lent
     {"carte": "chiffre", "valeur": "146", "texte": "buts en sélection"}
     {"carte": "citation", "texte": "...", "auteur": "..."}
     {"carte": "titre", "texte": "...", "sur": "..."}
     tout plan peut porter "legende": ["SURTITRE", "texte"] (bandeau en bas à gauche)
     tout plan (extrait ou photo) peut porter "stat" : chiffres ANIMÉS posés sur l'image (29/11, style ArmHistoires)
       {"stat": {"type": "compteur", "valeur": 105, "suffixe": " M€", "texte": "payés par le Barça"}}
       {"stat": {"type": "pourcentage", "valeur": 89, "texte": "de passes réussies"}}
       {"stat": {"type": "barres", "texte": "Buts par saison", "lignes": [["2023-24", 6], ["2024-25", 35]]}}
       {"stat": {"type": "fiche", "titre": "Saison 2024-25", "lignes": [["Buts", 35], ["Passes décisives", 16],
                 ["Matchs", 53]]}}
       valeurs décimales acceptées (« 8.5 » s'affiche « 8,5 ») ; "debut" (s) pour décaler l'entrée
     cartes plein écran façon ArmHistoires (29/11) :
       {"carte": "nombre", "valeur": "04", "style": "compte"}        chiffre en contour orange (compter : titres, buts)
       {"carte": "nombre", "valeur": "18", "style": "blanc"}         âge, nombre de matchs
       {"carte": "nombre", "valeur": "105.000.000 €", "style": "montant"}   montant blanc incliné
       {"carte": "nombre", "valeur": "222.000.000 €", "style": "or"}         gros transfert, salaire, prime
       {"carte": "nombre", "valeur": "36,65 km/h", "style": "unite"}
         fond noir à lueur orange, le chiffre « tique » de N+1 à N à l'entrée, 1,3 à 2,5 s, pas de légende
       {"carte": "phrase", "texte": "IL RENTRE ET IL FAIT TOUT"}   phrase de la voix, mot surligné en violet qui
         avance mot à mot (1 à 3,5 s, environ 1 par minute ; "couleur": "bleu" possible)
     "eclair": true sur un plan = flash de lumière bleu-blanc sur sa fin (avant un montant ou un changement de chapitre)
     les extraits vidéo sont étalonnés « boostés » (contraste, saturation, netteté) comme chez ArmHistoires
     et "img" sur une carte = photo floutée en fond
  config.json     {"sortie": "x.mp4", "musique": [["fichier.mp3", debut_s], ...], "qr": [[debut, duree], ...]}
                  (musique et qr facultatifs)
  marque.json     dans le dossier du documentaire OU dans le dossier parent (la chaîne) :
                  {"nom": "Ma Chaîne", "logo": "logo-blanc.png", "qr": "carte-qr.png", "couleur": "#E74D1B"}
                  chemins relatifs au fichier marque.json ; logo et qr facultatifs

Étapes (lancer depuis le dossier du documentaire, avec le python du venv créé à l'installation) :
  documentaire.py voix    -> build/voix.wav + timing.json
  documentaire.py plans   -> build/plans.json (durées), vérifications
  documentaire.py image N -> controle-N.jpg (milieu du plan N)
  documentaire.py apercu S -> apercu.mp4 (les S premières secondes, images + voix)
  documentaire.py rendu   -> vidéo finale 1920x1080, x264 CRF 20 preset slow, aac 160k, faststart
"""
import json, os, re, subprocess, sys, math, random
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ICI = os.path.dirname(os.path.abspath(__file__))
POL = os.path.join(os.path.dirname(ICI), "assets", "polices")
PROJ = os.getcwd()


def _marque():
    for dossier in (PROJ, os.path.dirname(PROJ)):
        f = os.path.join(dossier, "marque.json")
        if os.path.exists(f):
            m = json.load(open(f))
            for k in ("logo", "qr"):
                if m.get(k):
                    m[k] = os.path.join(dossier, m[k])
            return m
    return {}


MARQUE = _marque()
LOGO = MARQUE.get("logo") if MARQUE.get("logo") and os.path.exists(MARQUE["logo"]) else None
QR = MARQUE.get("qr") if MARQUE.get("qr") and os.path.exists(MARQUE["qr"]) else None
_c = MARQUE.get("couleur", "#E74D1B").lstrip("#")
ORANGE = tuple(int(_c[i:i + 2], 16) for i in (0, 2, 4))  # couleur d'accent des cartes et légendes
FONT_B = os.path.join(POL, "Inter-Bold.ttf")
FONT_M = os.path.join(POL, "Inter-Medium.ttf")
FONT_EXT = os.path.join(POL, "Michroma-Regular.ttf")
FONT_ANTON = os.path.join(POL, "Anton-Regular.ttf")
FONT_PHRASE = os.path.join(POL, "Montserrat-ExtraBold.otf")
W, H, FPS = 1920, 1080, 30
PAUSE = 0.45        # silence entre deux paragraphes
FONDU = 0.35        # fondu au noir entre deux scènes
PHOTO_MAX = 5.0     # une photo ne reste pas plus de 5 s sur le même cadrage
MUSIQUE_DB = -21    # musique sous la voix (voix à -16 LUFS)
VERSION = "skill-1"  # entre dans la clé du cache : changer à chaque modification du rendu

BUILD = os.path.join(PROJ, "build")
os.makedirs(os.path.join(BUILD, "seg"), exist_ok=True)


def sh(cmd):
    subprocess.run(cmd, check=True)


def duree(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", f]).strip())


def taille(f):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height", "-of", "csv=p=0:s=x", f]).decode().strip()
    w, h = o.split("x")[:2]
    return int(w), int(h)


# ---------------------------------------------------------------- voix
def etape_voix():
    d = json.load(open(os.path.join(PROJ, "decoupage.json")))
    n = len(d["paragraphes"])
    silence = os.path.join(BUILD, "silence.wav")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", str(PAUSE), silence])
    liste, debuts, t = [], [], 0.6
    for i in range(n):
        f = os.path.join(PROJ, "voix", f"p{i:02d}.mp3")
        assert os.path.exists(f), f"voix manquante : {f}"
        wav = os.path.join(BUILD, f"v{i:02d}.wav")
        sh(["ffmpeg", "-y", "-v", "error", "-i", f, "-ar", "48000", "-ac", "1", wav])
        debuts.append(t)
        t += duree(wav) + PAUSE
        liste += [wav, silence]
    with open(os.path.join(BUILD, "voix.txt"), "w") as f:
        f.write("file '%s'\n" % os.path.join(BUILD, "debut.wav"))
        for x in liste:
            f.write(f"file '{x}'\n")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.6",
        os.path.join(BUILD, "debut.wav")])
    brut = os.path.join(BUILD, "voix-brute.wav")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(BUILD, "voix.txt"), brut])
    sh(["ffmpeg", "-y", "-v", "error", "-i", brut, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
        os.path.join(BUILD, "voix.wav")])
    fin = duree(os.path.join(BUILD, "voix.wav")) + 1.5
    json.dump({"debuts": debuts, "fin": fin}, open(os.path.join(PROJ, "timing.json"), "w"), indent=1)
    print(f"voix : {fin/60:.1f} min, {n} paragraphes")


# ---------------------------------------------------------------- plans
def etape_plans():
    plan = json.load(open(os.path.join(PROJ, "plan.json")))
    t = json.load(open(os.path.join(PROJ, "timing.json")))
    debuts, fin = t["debuts"], t["fin"]
    assert len(plan) == len(debuts), f"plan.json : {len(plan)} scènes, voix : {len(debuts)}"
    sortie, alertes = [], []
    for k, liste in enumerate(plan):
        a = 0.0 if k == 0 else debuts[k] - PAUSE / 2
        b = fin if k + 1 == len(debuts) else debuts[k + 1] - PAUSE / 2
        dispo = b - a
        for p in liste:  # cartes ArmHistoires : durée courte et fixe
            if p.get("carte") in ("nombre", "phrase") and "duree" not in p:
                p["duree"] = 1.8 if p["carte"] == "nombre" else max(1.0, min(3.5, 0.32 * len(p["texte"].split())))
        fixe = lambda p: "video" in p or p.get("fixe") or p.get("carte") in ("nombre", "phrase")
        fixes = sum(p["duree"] for p in liste if fixe(p))
        souples = [p for p in liste if not fixe(p)]
        if fixes > dispo - 1.5 * len(souples):
            r = max(0.3, (dispo - 1.5 * len(souples)) / fixes)
            for p in liste:
                if fixe(p):
                    p["duree"] *= r
            fixes = sum(p["duree"] for p in liste if fixe(p))
        reste = dispo - fixes
        poids = sum(p.get("poids", 1) for p in souples) or 1
        plans = []
        for p in liste:
            if fixe(p):
                plans.append(dict(p))
            else:
                dd = reste * p.get("poids", 1) / poids
                if "img" in p and "carte" not in p and dd > PHOTO_MAX * 1.2:
                    n = math.ceil(dd / PHOTO_MAX)
                    for j in range(n):
                        plans.append(dict(p, duree=dd / n, variante=j))
                else:
                    plans.append(dict(p, duree=dd))
        if not souples and abs(fixes - dispo) > 0.05:
            r = dispo / fixes
            for p in plans:
                p["duree"] *= r
        t0 = a
        for j, p in enumerate(plans):
            p.update(debut=t0, scene=k, premier=j == 0, dernier=j == len(plans) - 1)
            t0 += p["duree"]
            sortie.append(p)
        if reste / max(1, len(souples)) > 9 and souples:
            alertes.append(f"scène {k} : {reste:.0f} s pour {len(souples)} plans souples, ajoute des images")
    # frames entières, sans dérive
    tf = 0
    for p in sortie:
        p["frames"] = max(1, round((p["debut"] + p["duree"]) * FPS) - tf)
        tf += p["frames"]
    json.dump(sortie, open(os.path.join(BUILD, "plans.json"), "w"), indent=1, ensure_ascii=False)
    vids = sum(1 for p in sortie if "video" in p)
    imgs = len({p["img"] for p in sortie if "img" in p})
    print(f"{len(sortie)} plans ({vids} extraits vidéo, {imgs} images différentes), {tf / FPS / 60:.1f} min")
    # règle du 29/11/2026 (style ArmHistoires) : des images qui bougent, pas un diaporama
    t_video = sum(p["duree"] for p in sortie if "video" in p)
    t_photo = sum(p["duree"] for p in sortie if "img" in p and "carte" not in p and "stat" not in p)
    part = t_video / max(1, tf / FPS)
    print(f"part de vidéo : {part:.0%} du temps (objectif 70 %), photos : {t_photo / max(1, tf / FPS):.0%}")
    json.dump({"part_video": part}, open(os.path.join(BUILD, "part-video.json"), "w"))
    if part < 0.7:
        alertes.append(f"seulement {part:.0%} de vidéo : ajoute des extraits (extraits.py) à la place des photos")
    suite = 0
    for p in sortie:
        suite = suite + 1 if ("img" in p and "carte" not in p and "stat" not in p) else 0
        if suite == 3:
            alertes.append(f"3 photos de suite vers {p['debut']:.0f} s (scène {p['scene']}) : glisse un extrait ou une stat")
    for x in alertes:
        print("ATTENTION", x)


# ---------------------------------------------------------------- dessin
def police(f, t):
    return ImageFont.truetype(f, t)


def lignes(d, txt, f, largeur):
    mots, out, cur = txt.split(), [], ""
    for m in mots:
        essai = (cur + " " + m).strip()
        if d.textlength(essai, font=f) <= largeur:
            cur = essai
        else:
            out.append(cur)
            cur = m
    if cur:
        out.append(cur)
    return out


def couvrir(im, fx=0.5, fy=0.4, w=W, h=H):
    r = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * r)), max(h, round(im.height * r))), Image.LANCZOS)
    x = min(max(0, round(im.width * fx - w / 2)), im.width - w)
    y = min(max(0, round(im.height * fy - h / 2)), im.height - h)
    return im.crop((x, y, x + w, y + h))


def fond_carte(p):
    if p.get("img"):
        im = Image.open(os.path.join(PROJ, p["img"])).convert("RGB")
        im = couvrir(im, p.get("fx", .5), p.get("fy", .4)).filter(ImageFilter.GaussianBlur(18))
        noir = Image.new("RGB", (W, H), (8, 8, 10))
        return Image.blend(im, noir, 0.72)
    im = Image.new("RGB", (W, H), (10, 10, 12))
    d = ImageDraw.Draw(im)
    for y in range(H):  # léger dégradé
        c = int(10 + 14 * (1 - abs(y - H / 2) / (H / 2)))
        d.line([(0, y), (W, y)], fill=(c, c, c + 2))
    return im


def dessiner_carte(p):
    im = fond_carte(p)
    d = ImageDraw.Draw(im)
    c = p["carte"]
    if c == "chiffre":
        f1, f2 = police(FONT_B, 260), police(FONT_M, 58)
        v = p["valeur"]
        d.text(((W - d.textlength(v, font=f1)) / 2, 300), v, font=f1, fill=ORANGE)
        y = 620
        for l in lignes(d, p["texte"].upper(), f2, 1400):
            d.text(((W - d.textlength(l, font=f2)) / 2, y), l, font=f2, fill="white")
            y += 74
    elif c == "citation":
        f1, f2 = police(FONT_B, 70), police(FONT_M, 40)
        ls = lignes(d, "« " + p["texte"] + " »", f1, 1500)
        y = (H - len(ls) * 88) / 2 - 40
        d.rectangle([150, y - 10, 160, y + len(ls) * 88], fill=ORANGE)
        for l in ls:
            d.text((200, y), l, font=f1, fill="white")
            y += 88
        d.text((200, y + 30), p.get("auteur", ""), font=f2, fill=(220, 220, 220))
    elif c == "titre":
        f1, f2 = police(FONT_B, 120), police(FONT_M, 46)
        ls = lignes(d, p["texte"].upper(), f1, 1600)
        y = (H - len(ls) * 130) / 2
        if p.get("sur"):
            s = p["sur"].upper()
            d.text(((W - d.textlength(s, font=f2)) / 2, y - 80), s, font=f2, fill=ORANGE)
        for l in ls:
            d.text(((W - d.textlength(l, font=f1)) / 2, y), l, font=f1, fill="white")
            y += 130
    return im


def bandeau(leg):
    """Légende en bas à gauche : surtitre orange + texte blanc sur un voile sombre."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f1, f2 = police(FONT_B, 34), police(FONT_B, 54)
    sur, txt = (leg + [""])[:2]
    voile = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    dv = ImageDraw.Draw(voile)
    for y in range(330):
        dv.line([(0, y), (W, y)], fill=(0, 0, 0, int(170 * y / 330)))
    im.alpha_composite(voile, (0, H - 330))
    d.rectangle([90, H - 196, 98, H - 96], fill=ORANGE)
    d.text((122, H - 200), sur.upper(), font=f1, fill=ORANGE)
    d.text((120, H - 158), txt, font=f2, fill="white")
    return im


# ---------------------------------------------------------------- rendu d'un plan
def _filtre_fondu(p):
    n, f = p["frames"], []
    if p.get("flash"):
        f.append("fade=t=in:st=0:d=0.18:color=white")
    elif p.get("premier") and p["scene"] > 0:
        f.append(f"fade=t=in:st=0:d={FONDU}")
    if p.get("dernier") and not p.get("sans_fondu_fin") and p.get("carte") not in ("nombre", "phrase"):
        f.append(f"fade=t=out:st={max(0, n / FPS - FONDU):.3f}:d={FONDU}")
    return f


def calque_texte(t):
    """Texte animé posé SUR l'image (motion design) : voile sombre + chiffre ou titre centré.
    t = {"chiffre": "146", "texte": "buts pour le Portugal"} ou {"titre": "Oslo", "sur": "27 septembre 2026"}."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    voile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dv = ImageDraw.Draw(voile)
    for y in range(H):  # plus sombre au centre, là où est le texte
        a = int(150 * max(0.0, 1 - abs(y - H * 0.5) / (H * 0.55)))
        dv.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    im.alpha_composite(voile)
    d = ImageDraw.Draw(im)
    if "chiffre" in t:
        f1, f2 = police(FONT_B, 250), police(FONT_B, 60)
        v = t["chiffre"]
        d.text(((W - d.textlength(v, font=f1)) / 2, 300), v, font=f1, fill=ORANGE)
        y = 600
        for l in lignes(d, t.get("texte", "").upper(), f2, 1500):
            d.text(((W - d.textlength(l, font=f2)) / 2, y), l, font=f2, fill="white")
            y += 76
    else:
        f1, f2 = police(FONT_B, 150), police(FONT_B, 52)
        ls = lignes(d, t["titre"].upper(), f1, 1650)
        y = (H - len(ls) * 160) / 2 + 20
        if t.get("sur"):
            s = t["sur"].upper()
            d.text(((W - d.textlength(s, font=f2)) / 2, y - 90), s, font=f2, fill=ORANGE)
        for l in ls:
            d.text(((W - d.textlength(l, font=f1)) / 2, y), l, font=f1, fill="white")
            y += 160
    return im


# ---------------------------------------------------------------- stats animées (29/11, style ArmHistoires)
ROUGE_STAT = (232, 24, 24)


def _sortie(x):  # arrivée rapide puis douce (compteurs)
    return 1 - (1 - x) ** 3


def _nombre(v, dec):
    t = f"{v:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t


def _decimales(v):
    s = str(v)
    return len(s.split(".")[1]) if "." in s else 0


def image_stat(st, t, d):
    """Une image RGBA 1920x1080 de la stat à l'instant t (s) d'un plan de durée d."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    t0 = st.get("debut", 0.2)
    u = max(0.0, min(1.0, (t - t0) / 0.35))          # entrée du panneau
    k = _sortie(max(0.0, min(1.0, (t - t0 - 0.15) / st.get("montee", 1.0))))  # montée des chiffres
    fin = max(0.0, min(1.0, (d - t) / 0.25))          # sortie
    a = min(u, fin)
    if a <= 0:
        return im
    typ = st.get("type", "compteur")
    voile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dv = ImageDraw.Draw(voile)
    for y in range(0, H, 4):
        al = int(165 * a * max(0.0, 1 - abs(y - H * 0.52) / (H * 0.62)))
        dv.rectangle([0, y, W, y + 4], fill=(0, 0, 0, al))
    im.alpha_composite(voile)
    d_ = ImageDraw.Draw(im)
    dy = int(40 * (1 - _sortie(u)))
    blanc = (255, 255, 255, int(255 * a))
    rouge = ROUGE_STAT + (int(255 * a),)
    if typ == "compteur":
        v = float(st["valeur"]); dec = _decimales(st["valeur"])
        txt = st.get("prefixe", "") + _nombre(v * k, dec) + st.get("suffixe", "")
        f1, f2 = police(FONT_B, 280), police(FONT_B, 64)
        x = (W - d_.textlength(txt, font=f1)) / 2
        d_.text((x, 250 + dy), txt, font=f1, fill=rouge, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))
        lg = 520 * k
        d_.rectangle([W / 2 - lg / 2, 590 + dy, W / 2 + lg / 2, 600 + dy], fill=blanc)
        y = 630 + dy
        for l in lignes(d_, st.get("texte", "").upper(), f2, 1500):
            d_.text(((W - d_.textlength(l, font=f2)) / 2, y), l, font=f2, fill=blanc)
            y += 80
    elif typ == "pourcentage":
        v = float(st["valeur"]); dec = _decimales(st["valeur"])
        cx, cy, r = W / 2, 430 + dy, 230
        d_.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, int(70 * a)), width=26)
        d_.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * v / 100 * k, fill=rouge, width=26)
        f1, f2 = police(FONT_B, 150), police(FONT_B, 64)
        txt = _nombre(v * k, dec) + " %"
        d_.text((cx - d_.textlength(txt, font=f1) / 2, cy - 95), txt, font=f1, fill=blanc)
        y = cy + r + 50
        for l in lignes(d_, st.get("texte", "").upper(), f2, 1500):
            d_.text(((W - d_.textlength(l, font=f2)) / 2, y), l, font=f2, fill=blanc)
            y += 80
    elif typ in ("barres", "fiche"):
        rows = st["lignes"]
        f0, f1, f2 = police(FONT_B, 70), police(FONT_B, 54), police(FONT_B, 84)
        titre = (st.get("titre") or st.get("texte") or "").upper()
        n = len(rows)
        hl = 130
        y0 = (H - n * hl) / 2 + 40 + dy
        x0, x1 = 360, 1560
        if titre:
            d_.text(((W - d_.textlength(titre, font=f0)) / 2, y0 - 130), titre, font=f0, fill=rouge)
        vmax = max(float(r[1]) for r in rows) or 1
        for j, (lab, val) in enumerate(rows):
            kj = _sortie(max(0.0, min(1.0, (t - t0 - 0.15 - 0.18 * j) / st.get("montee", 0.9))))
            aj = int(255 * a * min(1.0, max(0.0, (t - t0 - 0.18 * j) / 0.25)))
            if aj <= 0:
                continue
            y = y0 + j * hl
            dec = _decimales(val)
            num = _nombre(float(val) * kj, dec) + st.get("suffixe", "")
            if typ == "fiche":
                d_.rectangle([x0, y, x1, y + hl - 18], fill=(10, 10, 12, int(aj * 0.75)))
                d_.rectangle([x0, y, x0 + 12, y + hl - 18], fill=ROUGE_STAT + (aj,))
                d_.text((x0 + 50, y + 26), lab.upper(), font=f1, fill=(255, 255, 255, aj))
                d_.text((x1 - 40 - d_.textlength(num, font=f2), y + 12), num, font=f2, fill=ROUGE_STAT + (aj,))
            else:
                d_.text((x0, y + 30), lab.upper(), font=f1, fill=(255, 255, 255, aj))
                bx0, bx1 = x0 + 380, x1 - 200
                lg = (bx1 - bx0) * float(val) / vmax * kj
                d_.rectangle([bx0, y + 28, bx1, y + 88], fill=(255, 255, 255, int(aj * 0.15)))
                d_.rectangle([bx0, y + 28, bx0 + lg, y + 88], fill=ROUGE_STAT + (aj,))
                d_.text((bx0 + lg + 24, y + 16), num, font=f2, fill=(255, 255, 255, aj))
    return im


def calque_stat(st, n, chemin):
    """Écrit la stat animée en vidéo avec transparence (qtrle) de n images."""
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "qtrle", chemin], stdin=subprocess.PIPE)
    d = n / FPS
    for i in range(n):
        pr.stdin.write(image_stat(st, i / FPS, d).tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("calque de stat : ffmpeg a échoué")



# ---------------------------------------------------------------- cartes ArmHistoires (29/11)
def fond_orange(t):
    """Fond noir avec une grosse lueur orange floue en bas qui ondule doucement."""
    im = Image.new("RGB", (W // 4, H // 4), (0, 0, 0))
    d = ImageDraw.Draw(im)
    dx = math.sin(t * 2 * math.pi / 3) * 0.03 * W / 4
    lum = 1 + 0.08 * math.sin(t * 2 * math.pi / 2.3)
    cx, cy, rx, ry = W / 8 + dx, H / 4 * 1.05, W / 4 * 0.7, H / 4 * 0.35
    for j, c in enumerate([(71, 13, 2), (129, 30, 3), (169, 45, 6)]):
        f = 1 - j * 0.28
        d.ellipse([cx - rx * f, cy - ry * f, cx + rx * f, cy + ry * f], fill=tuple(min(255, int(v * lum)) for v in c))
    im = im.filter(ImageFilter.GaussianBlur(20)).resize((W, H), Image.BICUBIC)
    return im


def _texte_nombre(st, valeur):
    style = st.get("style", "blanc")
    calque = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)
    if style in ("compte", "blanc"):
        f = police(FONT_EXT, int(H * 0.27))
        bb = d.textbbox((0, 0), valeur, font=f)
        x, y = (W - (bb[2] - bb[0])) / 2 - bb[0], (H - (bb[3] - bb[1])) / 2 - bb[1] - 20
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dh = ImageDraw.Draw(halo)
        if style == "compte":
            dh.text((x, y), valeur, font=f, fill=(0, 0, 0, 0), stroke_width=22, stroke_fill=(240, 67, 16, 110))
            calque.alpha_composite(halo.filter(ImageFilter.GaussianBlur(14)))
            # contour seul : on trace le texte épais puis on évide l'intérieur
            plein = Image.new("L", (W, H), 0)
            ImageDraw.Draw(plein).text((x, y), valeur, font=f, fill=255, stroke_width=7, stroke_fill=255)
            creux = Image.new("L", (W, H), 0)
            ImageDraw.Draw(creux).text((x, y), valeur, font=f, fill=255)
            creux = creux.filter(ImageFilter.MinFilter(7))
            bord = ImageChops.subtract(plein, creux)
            c = Image.new("RGBA", (W, H), (240, 67, 16, 0))
            c.putalpha(bord)
            calque.alpha_composite(c)
        else:
            dh.text((x, y), valeur, font=f, fill=(255, 255, 255, 120))
            calque.alpha_composite(halo.filter(ImageFilter.GaussianBlur(22)))
            d.text((x, y), valeur, font=f, fill=(251, 253, 253, 255))
    else:
        uni = style == "unite"
        f = police(FONT_B if uni else FONT_ANTON, 100)
        largeur = W * (0.6 if uni else 0.88)
        t = 100
        while d.textlength(valeur, font=f) < largeur and t < 420:
            t += 10
            f = police(FONT_B if uni else FONT_ANTON, t)
        bb = d.textbbox((0, 0), valeur, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        txt = Image.new("RGBA", (int(tw + 80), int(th + 80)), (0, 0, 0, 0))
        dt = ImageDraw.Draw(txt)
        masque = Image.new("L", txt.size, 0)
        ImageDraw.Draw(masque).text((40 - bb[0], 40 - bb[1]), valeur, font=f, fill=255)
        if style == "or":
            couleurs = [(252, 252, 53), (249, 228, 3), (247, 195, 3), (250, 165, 8), (237, 153, 8)]
        else:
            couleurs = [(255, 255, 255), (217, 221, 224)]
        grad = Image.new("RGB", (1, len(couleurs)))
        for j, c in enumerate(couleurs):
            grad.putpixel((0, j), c)
        grad = grad.resize(txt.size, Image.BICUBIC)
        rempli = grad.convert("RGBA")
        rempli.putalpha(masque)
        if style == "or":
            biseau = Image.new("RGBA", txt.size, (138, 74, 0, 0))
            biseau.putalpha(masque)
            ombre = Image.new("RGBA", txt.size, (26, 5, 0, 0))
            ombre.putalpha(masque.filter(ImageFilter.GaussianBlur(8)))
            txt.alpha_composite(ombre, (10, 14))
            txt.alpha_composite(biseau, (0, 6))
        else:
            ombre = Image.new("RGBA", txt.size, (0, 0, 0, 0))
            ombre.putalpha(masque.filter(ImageFilter.GaussianBlur(6)))
            txt.alpha_composite(ombre, (6, 6))
            if uni:
                halo = Image.new("RGBA", txt.size, (255, 255, 255, 0))
                halo.putalpha(masque.filter(ImageFilter.GaussianBlur(18)).point(lambda p: int(p * 0.4)))
                txt.alpha_composite(halo)
        txt.alpha_composite(rempli)
        if style == "montant":
            txt = txt.transform(txt.size, Image.AFFINE, (1, 0.18, -0.09 * txt.size[1], 0, 1, 0), Image.BICUBIC)
        x, y = int((W - txt.width) / 2), int((H - txt.height) / 2 - 20)
        calque.alpha_composite(txt, (x, y))
        if style == "montant":
            ligne = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(ligne)
            yl = y + txt.height - 25
            l0, l1 = W / 2 - tw * 0.42, W / 2 + tw * 0.42
            for xx in range(int(l0), int(l1)):
                a = int(255 * min(1, (xx - l0) / 120, (l1 - xx) / 120))
                dl.line([(xx, yl), (xx, yl + 2)], fill=(255, 255, 255, a))
            calque.alpha_composite(ligne)
    return calque


def _moins_un(valeur):
    """« 18 » -> « 19 », « 04 » -> « 05 » (le chiffre tique d'un cran à l'entrée de la carte)."""
    m = re.search(r"\d+", valeur)
    if not m or not re.fullmatch(r"\d+", valeur.strip()):
        return valeur
    n = m.group(0)
    return valeur.replace(n, str(int(n) + 1).zfill(len(n)), 1)


def image_carte_arm(p, t, d):
    """Une image RGB des cartes « nombre » et « phrase » à l'instant t."""
    if p["carte"] == "nombre":
        fond = fond_orange(t)
        v = str(p["valeur"])
        txt = _texte_nombre(p, _moins_un(v) if t < 3 / FPS else v)
        z = 1 + 0.03 * t / max(d, 0.1)
        if z != 1:
            wz, hz = int(W * z), int(H * z)
            txt = txt.resize((wz, hz), Image.BICUBIC).crop(((wz - W) // 2, (hz - H) // 2, (wz - W) // 2 + W, (hz - H) // 2 + H))
        fond = fond.convert("RGBA")
        fond.alpha_composite(txt)
        return _vignette(fond.convert("RGB"))
    # phrase karaoké
    im = Image.new("RGB", (W, H), (0, 0, 0))
    rnd = random.Random(int(t * FPS) // 2)
    dd = ImageDraw.Draw(im)
    for _ in range(40):  # poussière de pellicule
        x, y = rnd.randrange(W), rnd.randrange(H)
        r = rnd.choice([1, 1, 2, 3])
        dd.ellipse([x, y, x + r, y + r], fill=(int(90 * rnd.random()),) * 3)
    for _ in range(2):
        x = rnd.randrange(W)
        dd.line([(x, 0), (x, H)], fill=(40, 40, 40), width=1)
    mots = p["texte"].upper().split()
    f = police(FONT_PHRASE, int(H * 0.048))
    esp = dd.textlength(" ", font=f)
    larg = [dd.textlength(m, font=f) for m in mots]
    total = sum(larg) + esp * (len(mots) - 1)
    x = (W - total) / 2
    y = H / 2 - H * 0.03
    k = min(len(mots) - 1, int(t / max(d, 0.1) * len(mots)))
    coul = (0, 118, 253) if p.get("couleur") == "bleu" else (110, 11, 214)
    for j, (m, lg) in enumerate(zip(mots, larg)):
        if j == k:
            dd.rounded_rectangle([x - 10, y - 6, x + lg + 10, y + H * 0.058], radius=5, fill=coul)
        dd.text((x, y), m, font=f, fill=(255, 255, 255))
        x += lg + esp
    return _vignette(im)


def _vignette(im):
    if not hasattr(_vignette, "masque"):
        yy, xx = [v.astype("float32") for v in __import__("numpy").mgrid[0:H, 0:W]]
        import numpy as np
        dist = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _vignette.masque = np.clip(1.25 - 0.55 * dist, 0.35, 1)[..., None]
    import numpy as np
    return Image.fromarray((np.asarray(im, np.float32) * _vignette.masque).astype("uint8"))


def calque_eclair(n, chemin, duree_flash=0.55):
    """Flash de lumière bleu-blanc sur la fin du plan (screen)."""
    base = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    d.polygon([(W / 16, H / 4), (W / 8, 0), (W / 4 * 0.7, 0), (W / 4 * 0.45, H / 4)], fill=(158, 200, 255, 255))
    d.ellipse([W / 16, H / 16, W / 6, H / 5], fill=(255, 255, 255, 255))
    base = base.filter(ImageFilter.GaussianBlur(15)).resize((W, H), Image.BICUBIC)
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "qtrle", chemin], stdin=subprocess.PIPE)
    noir = Image.new("RGB", (W, H), (0, 0, 0))
    vide = noir.tobytes()
    debut = n - int(duree_flash * FPS)
    for i in range(n):
        if i < debut:
            pr.stdin.write(vide)
            continue
        j = i - debut
        a = min(1.0, (j + 1) / 2)
        decal = int(max(0, j - int(0.3 * FPS)) * W * 0.04)
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        if decal < W:
            fr.alpha_composite(base, (decal, 0))
        fr = Image.blend(noir, fr.convert("RGB"), a)  # lumière pré-multipliée : le noir ne change rien en « screen »
        pr.stdin.write(fr.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("éclair : ffmpeg a échoué")


def _lisse(x):  # départ et arrivée en douceur
    return x * x * (3 - 2 * x)


def images_mouvement(base, n, mode, zoom):
    """Mouvement lent calculé image par image avec une précision sous-pixel (pas de tremblement,
    contrairement à zoompan qui arrondit au pixel). base = image 2W x 2H. Donne des images RGB brutes."""
    BW, BH = base.size
    if True:
        for k in range(n):
            u = _lisse(k / max(1, n - 1))
            if mode == "out":
                z = 1 + zoom * (1 - u)
            elif mode in ("gauche", "droite"):
                z = 1 + zoom * 0.7
            else:
                z = 1 + zoom * u
            w, h = BW / z, BH / z
            if mode == "gauche":
                cx = BW / 2 + (BW - w) * (0.15 - 0.3 * u)
            elif mode == "droite":
                cx = BW / 2 + (BW - w) * (-0.15 + 0.3 * u)
            else:
                cx = BW / 2
            cy = BH / 2
            x0, y0 = cx - w / 2, cy - h / 2
            im = base.transform((W, H), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BICUBIC)
            yield im.tobytes()


def rendre_plan(args):
    i, p = args
    # nom = empreinte du contenu du plan : une correction ne refait que les plans qui ont changé
    import hashlib
    cle = hashlib.md5(json.dumps({**{k: v for k, v in p.items() if k != "debut"}, "_v": VERSION}, sort_keys=True,
                                 ensure_ascii=False).encode()).hexdigest()[:12]
    out = os.path.join(BUILD, "seg", f"{cle}.mp4")
    if os.path.exists(out):
        return out
    n = p["frames"]
    d = n / FPS
    tmp = os.path.join(BUILD, "seg", f"tmp-{cle}")
    entrees, fc = [], []
    if "video" in p:
        src = os.path.join(PROJ, p["video"])
        w, h = taille(src)
        entrees = ["-ss", str(p.get("ss", 0)), "-t", f"{d + 0.5:.3f}", "-i", src]
        rz = p.get("recadre")  # [zoom, fx, fy] : recadrer (enlever un filigrane, resserrer)
        if w / h < 1.4:  # vidéo verticale ou carrée : fond flou
            fc.append(f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                      f"boxblur=30:5,eq=brightness=-0.15[fd];[b]scale=-2:{H}[av];[fd][av]overlay=(W-w)/2:0[v0]")
        elif rz:
            z, fx, fy = rz
            fc.append(f"[0:v]scale={round(W * z / 2) * 2}:{round(H * z / 2) * 2}:force_original_aspect_ratio=increase,"
                      f"crop={W}:{H}:(iw-{W})*{fx}:(ih-{H})*{fy}[v0]")
        else:
            fc.append(f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[v0]")
        vit = p.get("vitesse", 1)
        pts = f"setpts=PTS/{vit}," if vit != 1 else ""
        fc.append(f"[v0]{pts}fps={FPS},setsar=1,eq=contrast=1.15:saturation=1.22:gamma=0.95,unsharp=5:5:1.0:5:5:0.0,"
                  f"tpad=stop_mode=clone:stop_duration={d:.3f}[v1]")
    elif p.get("carte") in ("nombre", "phrase"):
        brut = (image_carte_arm(p, i_ / FPS, d).tobytes() for i_ in range(n))
        entrees = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
        fc.append("[0:v]setsar=1[v1]")
    else:
        if "carte" in p:
            base = dessiner_carte(p)
            zoom = 0.025
        else:
            base = couvrir(Image.open(os.path.join(PROJ, p["img"])).convert("RGB"),
                           p.get("fx", .5), p.get("fy", .4), W * 2, H * 2)
            zoom = 0.08
        if base.size != (W * 2, H * 2):
            base = base.resize((W * 2, H * 2), Image.LANCZOS)
        rnd = random.Random(cle)
        mode = p.get("mouvement") or rnd.choice(["in", "out", "gauche", "droite"] if "carte" not in p else ["in"])
        brut = images_mouvement(base, n, mode, zoom)
        entrees = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
        fc.append("[0:v]setsar=1[v1]")
    dernier, k = "v1", 1
    if isinstance(p.get("texte"), dict):
        calque_texte(p["texte"]).save(tmp + "-txt.png")
        entrees += ["-loop", "1", "-t", f"{d:.3f}", "-i", tmp + "-txt.png"]
        t0 = p["texte"].get("debut", 0.15)
        fc.append(f"[{k}:v]format=rgba,fade=t=in:st={t0}:d=0.3:alpha=1[tx]")
        fc.append(f"[{dernier}][tx]overlay=0:'max(0,36-(t-{t0})*150)':shortest=1[v{k + 1}]")
        dernier, k = f"v{k + 1}", k + 1
    if isinstance(p.get("stat"), dict):
        calque_stat(p["stat"], n, tmp + "-stat.mov")
        entrees += ["-i", tmp + "-stat.mov"]
        # l'image passe floue et sombre pendant la stat, comme chez ArmHistoires (lisible sur une pelouse claire)
        t0 = p["stat"].get("debut", 0.2)
        fc.append(f"[{dernier}]split[nt][fl];[fl]gblur=sigma=14,eq=brightness=-0.18:saturation=0.7[fl2];"
                  f"[nt][fl2]blend=all_expr='A*(1-clip((T-{t0})/0.35,0,1))+B*clip((T-{t0})/0.35,0,1)'[bf];"
                  f"[bf][{k}:v]overlay=0:0:format=auto[v{k + 1}]")
        dernier, k = f"v{k + 1}", k + 1
    if p.get("eclair"):
        calque_eclair(n, tmp + "-ecl.mov")
        entrees += ["-i", tmp + "-ecl.mov"]
        fc.append(f"[{k}:v]format=gbrp[ecl];[{dernier}]format=gbrp[bse];[bse][ecl]blend=all_mode=screen:shortest=1,"
                  f"format=yuv420p[v{k + 1}]")
        dernier, k = f"v{k + 1}", k + 1
    if p.get("legende"):
        bandeau(p["legende"]).save(tmp + "-leg.png")
        entrees += ["-i", tmp + "-leg.png"]
        fc.append(f"[{dernier}][{k}:v]overlay=0:0:enable='gte(t,0.4)'[v{k + 1}]")
        dernier, k = f"v{k + 1}", k + 1
    fondus = _filtre_fondu(p)
    fc.append(f"[{dernier}]" + ",".join(fondus + ["format=yuv420p"]) + "[out]")
    cmd = ["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", ";".join(fc), "-map", "[out]",
           "-frames:v", str(n), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-r", str(FPS), out + ".tmp.mp4"]
    if "video" in p:
        sh(cmd)
    else:
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for fr in brut:
                pr.stdin.write(fr)
        except BrokenPipeError:
            pass
        pr.stdin.close()
        if pr.wait() != 0:
            raise RuntimeError(f"plan {i} : ffmpeg a échoué")
    os.rename(out + ".tmp.mp4", out)
    for x in (tmp + "-txt.png", tmp + "-leg.png", tmp + "-stat.mov", tmp + "-ecl.mov"):
        if os.path.exists(x):
            os.remove(x)
    return out


def etape_image(n):
    plans = json.load(open(os.path.join(BUILD, "plans.json")))
    p = plans[n]
    seg = rendre_plan((n, p))
    sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{p['frames'] / FPS / 2:.2f}", "-i", seg, "-frames:v", "1",
        os.path.join(PROJ, f"controle-{n}.jpg")])
    print(os.path.join(PROJ, f"controle-{n}.jpg"))


def etape_rendu():
    cfg = json.load(open(os.path.join(PROJ, "config.json")))
    pv = os.path.join(BUILD, "part-video.json")
    part = json.load(open(pv))["part_video"] if os.path.exists(pv) else 0
    if part < 0.5 and not cfg.get("photos_ok"):
        sys.exit(f"REFUS : {part:.0%} de vidéo seulement (minimum 50 %, objectif 70 %). Ajoute des extraits "
                 f"avec extraits.py, ou mets \"photos_ok\": true dans config.json si c'est voulu.")
    plans = json.load(open(os.path.join(BUILD, "plans.json")))
    with ProcessPoolExecutor(max_workers=max(2, (os.cpu_count() or 4) - 1)) as ex:
        segs = list(ex.map(rendre_plan, list(enumerate(plans))))
    with open(os.path.join(BUILD, "segs.txt"), "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    images = os.path.join(BUILD, "images.mp4")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(BUILD, "segs.txt"),
        "-c", "copy", images])
    total = sum(p["frames"] for p in plans) / FPS
    # musique : chaque morceau découpé à part (pas de -stream_loop infini dans une seule commande :
    # avec 10 entrées en boucle, ffmpeg se bloquait), puis mélangés dans build/musique.wav
    morceaux = []
    pistes = [[f if os.path.isabs(f) else os.path.join(PROJ, f), t] for f, t in cfg.get("musique", [])]
    if not pistes:  # pas de musique : piste muette
        m = os.path.join(BUILD, "mus00.wav")
        sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total + 2:.2f}", m])
        morceaux.append((m, 0))
    for j, (fich, t0) in enumerate(pistes):
        t1 = pistes[j + 1][1] if j + 1 < len(pistes) else total
        lg = t1 - t0 + 2
        m = os.path.join(BUILD, f"mus{j:02d}.wav")
        sh(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", fich, "-t", f"{lg:.2f}",
            "-af", f"afade=t=in:d=2,afade=t=out:st={max(0, lg - 2):.2f}:d=2,volume={MUSIQUE_DB}dB",
            "-ar", "48000", "-ac", "2", m])
        morceaux.append((m, t0))
    musique = os.path.join(BUILD, "musique.wav")
    ent, fm = [], []
    for j, (m, t0) in enumerate(morceaux):
        ent += ["-i", m]
        fm.append(f"[{j}:a]adelay={int(t0 * 1000)}|{int(t0 * 1000)}[m{j}]")
    fm.append("".join(f"[m{j}]" for j in range(len(morceaux))) +
              f"amix=inputs={len(morceaux)}:normalize=0,atrim=0:{total:.3f}[a]")
    sh(["ffmpeg", "-y", "-v", "error", *ent, "-filter_complex", ";".join(fm), "-map", "[a]", musique])
    qr_en = "+".join(f"between(t,{a},{a + b})" for a, b in cfg.get("qr", []) + [[total - 20, 20]])
    ent = ["-i", images, "-i", os.path.join(BUILD, "voix.wav"), "-i", musique]
    fc = ["[0:v]vignette=PI/5[v0]",
          f"[1:a]aformat=channel_layouts=stereo[vx];[vx][2:a]amix=inputs=2:normalize=0,atrim=0:{total:.3f},"
          f"alimiter=limit=0.95[aout]"]
    v, k = "v0", 3
    if LOGO:  # petit logo en haut à droite, en permanence
        ent += ["-loop", "1", "-i", LOGO]
        fc += [f"[{k}:v]scale=150:-1,format=rgba,colorchannelmixer=aa=0.85[lg]", f"[{v}][lg]overlay=W-w-50:42:shortest=1[v{k}]"]
        v, k = f"v{k}", k + 1
    if QR:  # carte QR en bas à droite : pendant les plages "qr" de config.json et les 20 dernières secondes
        ent += ["-loop", "1", "-i", QR]
        fc += [f"[{k}:v]scale=360:-1[qr]", f"[{v}][qr]overlay=W-w-50:H-h-60:enable='{qr_en}':shortest=1[v{k}]"]
        v, k = f"v{k}", k + 1
    fc.append(f"[{v}]format=yuv420p[vout]")
    sortie = os.path.join(PROJ, cfg["sortie"])
    sh(["ffmpeg", "-y", "-v", "error", *ent, "-filter_complex", ";".join(fc),
        "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", f"{total:.3f}", sortie])
    print("rendu :", sortie, f"{duree(sortie) / 60:.1f} min")


def etape_apercu(jusqua):
    """Aperçu rapide des premières secondes (images + voix, sans musique) : apercu.mp4."""
    plans = json.load(open(os.path.join(BUILD, "plans.json")))
    idx = [k for k, p in enumerate(plans) if p["debut"] < jusqua]
    with ProcessPoolExecutor(max_workers=max(2, (os.cpu_count() or 4) - 1)) as ex:
        segs = list(ex.map(rendre_plan, [(k, plans[k]) for k in idx]))
    liste = os.path.join(BUILD, "apercu.txt")
    with open(liste, "w") as f:
        for x in segs:
            f.write(f"file '{x}'\n")
    fin = sum(plans[k]["frames"] for k in idx) / FPS
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", liste, "-i", os.path.join(BUILD, "voix.wav"),
        "-map", "0:v", "-map", "1:a", "-t", f"{fin:.2f}", "-c:v", "libx264", "-crf", "20", "-preset", "fast",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", os.path.join(PROJ, "apercu.mp4")])
    print(f"aperçu : {len(idx)} plans, {fin:.1f} s -> apercu.mp4")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    e = sys.argv[1]
    if e == "voix":
        etape_voix()
    elif e == "plans":
        etape_plans()
    elif e == "image":
        etape_image(int(sys.argv[2]))
    elif e == "apercu":
        etape_apercu(float(sys.argv[2]) if len(sys.argv) > 2 else 40)
    elif e == "rendu":
        etape_rendu()
