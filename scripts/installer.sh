#!/usr/bin/env bash
# Installe ce qu'il faut pour le skill documentaire-foot (macOS ou Linux ; sous Windows, utiliser WSL).
# Crée un environnement Python dans <skill>/.venv avec Pillow, numpy et yt-dlp.
# Usage : bash scripts/installer.sh
set -e
ICI="$(cd "$(dirname "$0")/.." && pwd)"

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg manque."
  if command -v brew >/dev/null 2>&1; then
    echo "Installation par Homebrew..."; brew install ffmpeg
  else
    echo "Installe-le : macOS 'brew install ffmpeg' (https://brew.sh), Ubuntu 'sudo apt install ffmpeg'."; exit 1
  fi
fi

PY="$(command -v python3 || true)"
[ -z "$PY" ] && { echo "python3 manque (https://www.python.org/downloads/)"; exit 1; }

"$PY" -m venv "$ICI/.venv"
"$ICI/.venv/bin/pip" install -q --upgrade pip
"$ICI/.venv/bin/pip" install -q pillow numpy yt-dlp
echo
echo "OK. Python du skill : $ICI/.venv/bin/python"
echo "ffmpeg : $(ffmpeg -version | head -1)"
echo "yt-dlp : $("$ICI/.venv/bin/yt-dlp" --version)"
echo "Facultatif pour détourer les photos hors Mac : $ICI/.venv/bin/pip install 'rembg[cpu]'"
