"""Texto -> fonemas (eSpeak) e regras de sotaque."""
import json
import re
from pathlib import Path

import espeakng_loader
from phonemizer import phonemize
from phonemizer.backend.espeak.wrapper import EspeakWrapper

EspeakWrapper.set_library(espeakng_loader.get_library_path())
EspeakWrapper.set_data_path(espeakng_loader.get_data_path())

PERFIS = Path(__file__).parent / "perfis"


def sotaques():
    return sorted(p.parent.name for p in PERFIS.glob("*/regras.json"))


def fonemas(texto, sotaque="padrao"):
    ps = phonemize(texto, language="pt-br", preserve_punctuation=True, with_stress=True).strip()
    perfil = json.loads((PERFIS / sotaque / "regras.json").read_text(encoding="utf-8"))
    for padrao, troca in perfil["regras"]:
        ps = re.sub(padrao, troca, ps)
    return ps
