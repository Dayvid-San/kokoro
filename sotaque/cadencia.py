"""Mede a cadencia de uma gravacao e aplica na sintese, sem LLM.

copiar: a mesma frase da gravacao, som a som.
perfil: poucos numeros (velocidade, tonica, final, melodia) para qualquer frase.
"""
import librosa
import numpy as np
import torch

from .motor import AMOSTRAS_POR_UNIDADE as Q
from .motor import SR

HOP = 240
VOGAIS = "aeiouɐɑɔəɛɪʊæɨ"
PAUSAS = ".,!?;:"


def _mfcc(x):
    c = librosa.feature.mfcc(y=x, sr=SR, n_mfcc=20, hop_length=HOP, n_fft=1024)[1:]
    return (c - c.mean(1, keepdims=True)) / (c.std(1, keepdims=True) + 1e-6)


def _altura(x):
    return librosa.pyin(x, fmin=65, fmax=400, sr=SR, hop_length=HOP, frame_length=1024)[0]


def alinhar(motor, ps, gravacao, voz_guia="pm_alex"):
    """Descobre quanto cada som durou na gravacao (alinhamento por DTW)."""
    guia, dur = motor.sintetizar(ps, voz_guia)
    custo, caminho = librosa.sequence.dtw(_mfcc(guia), _mfcc(gravacao), metric="cosine")
    caminho = caminho[::-1]
    limites = np.concatenate([[0], np.cumsum(dur.numpy())]) * Q / HOP
    novos = np.interp(limites, caminho[:, 0], caminho[:, 1])
    novos[0] = 0
    medida = np.maximum(1, np.diff(np.round(novos * HOP / Q))).astype(int)
    return {
        "dur_modelo": dur.numpy().astype(int),
        "dur_medida": medida,
        "custo": float(custo[-1, -1] / len(caminho)),
    }


def _funcao_f0(dur, curva):
    """Monta f0_fn: curva(t, hz_do_modelo, tem_voz) -> novo hz."""
    total = float(dur.sum()) * Q / SR

    def fn(f):
        p = f.detach().numpy().reshape(-1).astype(float)
        t = (np.arange(p.size) + 0.5) * total / p.size
        voz = p > 50
        novo = curva(t, p, voz) if voz.any() else p
        return torch.tensor(np.where(voz, novo, p), dtype=f.dtype).reshape(f.shape)

    return fn


def copiar(alinhamento, gravacao):
    """Controles para repetir duracao e melodia da gravacao (mesma frase)."""
    dur = torch.tensor(alinhamento["dur_medida"]).long()
    f_rec = _altura(gravacao)
    ok = ~np.isnan(f_rec)
    if not ok.any():
        return {"dur_override": dur}
    tv = np.arange(len(f_rec)) * HOP / SR
    mediana = np.median(f_rec[ok])

    def curva(t, p, voz):
        alvo = np.exp(np.interp(t, tv[ok], np.log(f_rec[ok]))) / mediana * np.median(p[voz])
        tem = np.interp(t, tv, ok.astype(float)) > 0.5
        return np.where(tem, alvo, p)

    return {"dur_override": dur, "f0_fn": _funcao_f0(dur, curva)}


def _tonicas(simbolos):
    """Indices (no vetor de duracoes) das vogais tonicas."""
    achadas, tonica = [], False
    for i, c in enumerate(simbolos, start=1):
        if c == "ˈ":
            tonica = True
        elif tonica and c in VOGAIS:
            achadas.append(i)
            tonica = False
    return achadas


def _limitar(v, a=0.6, b=1.8):
    return float(np.clip(v, a, b))


def extrair_perfil(motor, ps, gravacao):
    """Resume a gravacao em regras numericas, comparando com o modelo."""
    al = alinhar(motor, ps, gravacao)
    s = motor.simbolos(ps)
    d, m = al["dur_modelo"].astype(float), al["dur_medida"].astype(float)
    fala = [i for i, c in enumerate(s, start=1) if c not in PAUSAS + " "]
    velocidade = m[fala].sum() / d[fala].sum()
    ton = _tonicas(s)
    razao = lambda idx: (m[idx].sum() / d[idx].sum()) / velocidade if idx else 1.0
    perfil = {
        "duracao": _limitar(velocidade),
        "tonica": _limitar(razao(ton[:-1])),
        "tonica_final": _limitar(razao(ton[-1:])),
        "amplitude_melodia": 1.0,
        "final_semitons": 0.0,
        "custo_alinhamento": al["custo"],
    }
    # melodia: compara a gravacao com a guia do modelo
    guardado = {}
    motor.sintetizar(ps, "pm_alex", f0_fn=lambda f: guardado.setdefault("f0", f))
    modelo = guardado["f0"].numpy().reshape(-1)
    rec = _altura(gravacao)
    rec, modelo = rec[~np.isnan(rec)], modelo[modelo > 50]
    if len(rec) > 20 and len(modelo) > 20:
        st = lambda x: 12 * np.log2(x / np.median(x))
        a, b = st(rec), st(modelo)
        iqr = lambda x: np.subtract(*np.percentile(x, [75, 25]))
        fim = lambda x: np.median(x[int(len(x) * 0.85):])
        perfil["amplitude_melodia"] = _limitar(iqr(a) / (iqr(b) + 1e-6))
        perfil["final_semitons"] = float(np.clip(fim(a) - fim(b), -4, 4))
    return perfil


def aplicar_perfil(motor, ps, voz, perfil):
    """Controles para uma frase qualquer a partir do perfil."""
    _, base = motor.sintetizar(ps, voz)
    d = base.numpy().astype(float) * perfil["duracao"]
    ton = _tonicas(motor.simbolos(ps))
    for i in ton[:-1]:
        d[i] *= perfil["tonica"]
    for i in ton[-1:]:
        d[i] *= perfil["tonica_final"]
    dur = torch.tensor(np.maximum(1, np.round(d))).long()

    def curva(t, p, voz_ativa):
        mediana = np.median(p[voz_ativa])
        novo = mediana * np.power(np.maximum(p, 1) / mediana, perfil["amplitude_melodia"])
        rampa = np.clip((t / t[-1] - 0.75) / 0.25, 0, 1)
        return novo * np.power(2, rampa * perfil["final_semitons"] / 12)

    return {"dur_override": dur, "f0_fn": _funcao_f0(dur, curva)}
