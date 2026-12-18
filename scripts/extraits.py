#!/usr/bin/env python3
"""Récolte des extraits vidéo (b-rolls) d'un documentaire foot.

Le style visé est fait presque entièrement d'images qui BOUGENT (au moins 70 % d'extraits vidéo).
Écris la liste des extraits voulus dans `<dossier du doc>/sources/extraits-demandes.json` :
  [{"nom": "barca-presentation-2017", "recherche": "Dembélé présentation Camp Nou 2017", "debut": 20, "duree": 12},
   {"nom": "psg-but-arsenal", "url": "https://www.youtube.com/watch?v=...", "debut": 61, "duree": 8},
   {"nom": "stade-nuit", "recherche": "stadium night crowd b-roll", "generique": true}]
  - "url" (YouTube, Dailymotion, X...) ou "recherche" (mots-clés, en anglais souvent plus riche)
  - "debut" en secondes dans la source (défaut : 25 % de la vidéo), "duree" 6 à 15 s (défaut 10)
puis lance :
  python extraits.py <dossier du doc>            # télécharge ce qui manque (YouTube, sinon Dailymotion)
  python extraits.py <dossier du doc> --essai    # dit ce qu'il ferait
Résultat : `sources/videos/<nom>.mp4` (muet, 1080p au plus, H.264), une ligne dans `sources/CATALOGUE.md`,
et dans la demande : "fait", "source", "url_trouvee". Ce qui n'a pas pu être pris garde "a_refaire": true.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from pathlib import Path

_venv = os.path.join(os.path.dirname(sys.executable), "yt-dlp")
YTDLP = next((p for p in [_venv, shutil.which("yt-dlp") or "", "/opt/homebrew/bin/yt-dlp"]
              if p and os.path.exists(p)), "yt-dlp")
ESSAI = "--essai" in sys.argv


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def ytdlp(*args, timeout=240):
    try:
        return subprocess.run([YTDLP, "--no-update", "--no-warnings", *args], capture_output=True, text=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 1, "", f"trop long (plus de {timeout} s)")


def chercher_youtube(q, n=6):
    r = ytdlp("--flat-playlist", "--print", "%(id)s\t%(duration)s\t%(title)s", f"ytsearch{n}:{q}", timeout=200)
    out = []
    for l in r.stdout.splitlines():
        i, d, t = (l.split("\t") + ["", ""])[:3]
        try:
            d = float(d)
        except ValueError:
            d = 0
        if 20 < d < 3600:
            out.append((f"https://www.youtube.com/watch?v={i}", d, t))
    return out


def chercher_dailymotion(q, n=8):
    u = "https://api.dailymotion.com/videos?" + urllib.parse.urlencode(
        {"search": q, "limit": n, "fields": "id,title,duration,private", "sort": "relevance"})
    try:
        d = json.load(urllib.request.urlopen(u, timeout=30))
    except Exception as e:
        log(f"dailymotion : {e}")
        return []
    return [(f"https://www.dailymotion.com/video/{v['id']}", v["duration"], v["title"])
            for v in d.get("list", []) if not v.get("private") and 20 < v.get("duration", 0) < 3600]


def telecharger(url, debut, duree, sortie):
    """Télécharge la tranche [debut, debut+duree] puis la ré-encode muette en 1080p au plus."""
    tmp = tempfile.mkdtemp(prefix="extrait-")
    try:
        r = ytdlp("-f", "bv*[height<=1080][ext=mp4]/bv*[height<=1080]/best[height<=1080]/best",
                  "--download-sections", f"*{debut:.1f}-{debut + duree + 1:.1f}",
                  "-o", f"{tmp}/x.%(ext)s", url, timeout=300)
        fichiers = [f for f in Path(tmp).glob("x.*") if f.suffix not in (".part", ".ytdl")]
        if r.returncode != 0 or not fichiers:
            err = (r.stderr.strip().splitlines() or ["?"])[-1]
            return False, err[:200]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(fichiers[0]), "-t", f"{duree:.2f}", "-an",
                        "-vf", "scale='min(1920,iw)':-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(sortie)], check=True)
        return True, ""
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def duree_source(url):
    r = ytdlp("--print", "%(duration)s", "--skip-download", url, timeout=90)
    try:
        return float(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return 0


def traiter(dossier, sources_ok=("youtube", "dailymotion")):
    """Traite les demandes d'un dossier de documentaire. Renvoie (faits, a_refaire)."""
    dossier = Path(dossier)
    fdem = dossier / "sources" / "extraits-demandes.json"
    if not fdem.exists():
        log(f"rien à faire : {fdem} absent")
        return 0, 0
    demandes = json.loads(fdem.read_text())
    vdir = dossier / "sources" / "videos"
    vdir.mkdir(parents=True, exist_ok=True)
    cat = dossier / "sources" / "CATALOGUE.md"
    deja = {d.get("url_trouvee") for d in demandes if d.get("url_trouvee")}
    faits = attente = 0
    YT_BLOQUE = False
    for d in demandes:
        nom = re.sub(r"[^a-z0-9-]+", "-", d["nom"].lower()).strip("-")
        sortie = vdir / f"{nom}.mp4"
        if sortie.exists() and sortie.stat().st_size > 10000:
            d["fait"] = True
            continue
        duree = float(d.get("duree", 10))
        candidats = []
        if d.get("url"):
            src = "youtube" if "youtu" in d["url"] else "autre"
            if src != "youtube" or "youtube" in sources_ok:
                candidats.append((d["url"], 0, d.get("titre", ""), src))
        elif d.get("recherche"):
            if "youtube" in sources_ok:
                candidats += [(u, du, t, "youtube") for u, du, t in chercher_youtube(d["recherche"])]
            if "dailymotion" in sources_ok:
                candidats += [(u, du, t, "dailymotion") for u, du, t in chercher_dailymotion(d["recherche"])]
        candidats = [c for c in candidats if c[0] not in deja]
        if ESSAI:
            log(f"{nom} : {len(candidats)} candidats ({', '.join(c[3] for c in candidats[:4])})")
            continue
        ok = False
        essais = 0
        for url, du, titre, src in candidats:
            if (YT_BLOQUE and src == "youtube") or essais >= 5:
                continue
            essais += 1
            debut = d.get("debut")
            if debut is None:
                du = du or duree_source(url)
                debut = max(0.0, du * 0.25) if du else 20.0
            ok, err = telecharger(url, float(debut), duree, sortie)
            if ok:
                d.update(fait=True, source=src, url_trouvee=url, titre_source=titre, debut_source=debut,
                         a_refaire=False)
                deja.add(url)
                with open(cat, "a") as f:
                    f.write(f"- video {nom} : {titre or url} | {url} | {debut:.0f}s +{duree:.0f}s | {src} | "
                            f"extrait court muet sous la voix (usage documentaire)\n")
                log(f"OK {nom} <- {src} {url}")
                faits += 1
                break
            log(f"échec {nom} sur {url} : {err}")
            if src == "youtube" and ("not a bot" in err or "Sign in" in err):
                YT_BLOQUE = True  # YouTube bloque cette machine : on passe aux autres sources
        if not ok:
            d["a_refaire"] = True
            attente += 1
    if not ESSAI:
        fdem.write_text(json.dumps(demandes, ensure_ascii=False, indent=1))
    log(f"{dossier} : {faits} extraits pris, {attente} à refaire (change la recherche ou donne une url)")
    return faits, attente


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args:
        traiter(args[0])
    else:
        print(__doc__)
