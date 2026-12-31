"""Uso: python -m sotaque --help"""
import argparse
import json
from pathlib import Path

from . import audio, cadencia
from .fonetica import fonemas, sotaques
from .motor import Motor


def main():
    p = argparse.ArgumentParser(prog="python -m sotaque", description="Sintese com sotaque e cadencia.")
    p.add_argument("--texto", required=True, help="frase a sintetizar")
    p.add_argument("--sotaque", default="sergipano", choices=sotaques())
    p.add_argument("--voz", default="pf_dora", help="pf_dora, pm_alex ou pm_santa")
    p.add_argument("--saida", default="saida.mp3")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--audio", help="gravacao DA MESMA FRASE: copia a cadencia")
    g.add_argument("--perfil", help="perfil salvo com --salvar-perfil: vale para qualquer frase")
    p.add_argument("--trecho", help="parte do audio, ex.: 0.8-6.9")
    p.add_argument("--salvar-perfil", help="grava o perfil de cadencia do --audio em um .json")
    a = p.parse_args()
    if (a.salvar_perfil or a.trecho) and not a.audio:
        p.error("--salvar-perfil e --trecho precisam de --audio")

    motor = Motor()
    ps = fonemas(a.texto, a.sotaque)
    controles = {}
    if a.audio:
        gravacao = audio.carregar(a.audio, a.trecho)
        al = cadencia.alinhar(motor, ps, gravacao)
        print(f"custo do alinhamento: {al['custo']:.2f} (quanto menor, melhor)")
        controles = cadencia.copiar(al, gravacao)
        if a.salvar_perfil:
            perfil = cadencia.extrair_perfil(motor, ps, gravacao)
            Path(a.salvar_perfil).write_text(json.dumps(perfil, indent=2), encoding="utf-8")
            print(f"perfil salvo em {a.salvar_perfil}")
    elif a.perfil:
        perfil = json.loads(Path(a.perfil).read_text(encoding="utf-8"))
        controles = cadencia.aplicar_perfil(motor, ps, a.voz, perfil)

    x, _ = motor.sintetizar(ps, a.voz, **controles)
    audio.salvar(a.saida, x)
    print(f"audio salvo em {a.saida}")


if __name__ == "__main__":
    main()
