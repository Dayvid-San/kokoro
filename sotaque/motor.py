"""Carrega o Kokoro e sintetiza com duracao e altura controlaveis."""
import os
from pathlib import Path

import torch
from huggingface_hub import hf_hub_download
from kokoro.model import KModel

REPO = "hexgrad/Kokoro-82M"
SR = 24000
AMOSTRAS_POR_UNIDADE = 600  # 1 unidade de duracao = 25 ms


class Motor:
    def __init__(self):
        pasta = os.environ.get("KOKORO_PESOS")  # opcional: pesos ja baixados
        self.pasta = Path(pasta) if pasta else None
        self.modelo = KModel(
            repo_id=REPO,
            config=self._arquivo("config.json"),
            model=self._arquivo("kokoro-v1_0.pth"),
        ).eval()

    def _arquivo(self, nome):
        if self.pasta:
            return str(self.pasta / nome)
        return hf_hub_download(REPO, nome)

    def simbolos(self, ps):
        return [c for c in ps if c in self.modelo.vocab]

    def sintetizar(self, ps, voz, velocidade=1.0, **controles):
        cs = self.simbolos(ps)
        if not cs or len(cs) > 510:
            raise SystemExit("Texto vazio ou longo demais: use uma frase por vez.")
        ids = torch.LongTensor([[0, *[self.modelo.vocab[c] for c in cs], 0]])
        pacote = torch.load(self._arquivo(f"voices/{voz}.pt"), weights_only=True)
        torch.manual_seed(0)
        audio, dur = self.modelo.forward_with_tokens(ids, pacote[len(cs) - 1], velocidade, **controles)
        return audio.numpy(), dur
