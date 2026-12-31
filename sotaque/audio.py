"""Leitura e escrita de audio (precisa do ffmpeg instalado)."""
import subprocess
import tempfile
from pathlib import Path

import librosa
import soundfile as sf

from .motor import SR


def carregar(caminho, trecho=None):
    """Le qualquer formato; trecho = 'inicio-fim' em segundos. Corta o silencio das pontas."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = str(Path(tmp) / "a.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(Path(caminho).resolve()),
                        "-ac", "1", "-ar", str(SR), wav], check=True)
        x, _ = sf.read(wav, dtype="float32")
    if trecho:
        inicio, fim = (float(v) for v in trecho.split("-"))
        x = x[int(inicio * SR):int(fim * SR)]
    x, _ = librosa.effects.trim(x, top_db=30)
    return x


def salvar(caminho, x):
    with tempfile.TemporaryDirectory() as tmp:
        wav = str(Path(tmp) / "s.wav")
        sf.write(wav, x, SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav,
                        str(Path(caminho).resolve())], check=True)
