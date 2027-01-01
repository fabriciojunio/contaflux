"""Até onde a contagem aguenta.

Os parâmetros do detector foram ajustados nas cenas da suíte, então acertar nelas
diz pouco. Este estudo usa cenas que não participaram do ajuste e piora uma
condição de cada vez até o método quebrar. O resultado é a fronteira de uso, e não
uma nota.

    python estudos/resistencia.py                # roda tudo e grava o resultado
    python estudos/resistencia.py --cenas 4      # versão curta, para conferir
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from contaflux import __version__
from contaflux.avaliacao import Placar, Travessia, avaliar
from contaflux.cena import GeradorDeCena, ParametrosCena, veiculos_regulares, via_de_mao_dupla
from contaflux.contagem import Linha
from contaflux.perfis import RODOVIA
from contaflux.pipeline import ContadorDeFluxo

DESTINO = Path(__file__).with_name('resistencia.json')
PRIMEIRA_SEMENTE = 9000
"""Longe das sementes da suíte e do ajuste, que vão até pouco mais de 1000."""

LINHA = Linha(320, 60, 320, 340)
TOLERANCIA_S = 0.4


@dataclass(frozen=True)
class Condicao:
    nome: str
    unidade: str
    valores: tuple[float, ...]
    montar: Callable[[int, float], ParametrosCena]


def _mao_unica(semente: int, intervalo: int = 26, **extras) -> ParametrosCena:
    quadros = 20 + 8 * intervalo + 170
    p = ParametrosCena(quadros=quadros, semente=semente, **extras)
    p.veiculos = veiculos_regulares(8, p, intervalo=intervalo)
    return p


def _mao_dupla(semente: int, intervalo: float) -> ParametrosCena:
    p = ParametrosCena(quadros=int(20 + 4.5 * intervalo + 190), semente=semente)
    p.veiculos = via_de_mao_dupla(4, p, intervalo=int(intervalo))
    return p


CONDICOES = {
    'ruido': Condicao(
        'Ruído do sensor', 'desvio em tons', (4, 8, 12, 16, 20), lambda s, v: _mao_unica(s, ruido=v)
    ),
    'luz': Condicao(
        'Oscilação da luz',
        '% do brilho',
        (0, 5, 10, 20, 30),
        lambda s, v: _mao_unica(s, oscilacao_luz=v / 100),
    ),
    'mao_unica': Condicao(
        'Intervalo, mão única',
        'quadros entre veículos',
        (26, 16, 12, 8, 6),
        lambda s, v: _mao_unica(s, intervalo=int(v)),
    ),
    'mao_dupla': Condicao(
        'Intervalo, mão dupla', 'quadros entre veículos', (52, 36, 28, 20, 14), _mao_dupla
    ),
}


def medir_cena(chave: str, valor: float, semente: int) -> tuple[int, int, int]:
    cv2.setNumThreads(1)
    cena = GeradorDeCena(CONDICOES[chave].montar(semente, valor))
    fps = cena.parametros.fps
    contador = ContadorDeFluxo(LINHA, fps=fps)
    for quadro in cena.quadros():
        contador.processar(quadro)

    gabarito = [
        Travessia(
            quadro / fps, RODOVIA.rotulo_negativo if v.sentido > 0 else RODOVIA.rotulo_positivo
        )
        for quadro, v in cena.quando_cruzam(LINHA.x1)
    ]
    contados = [Travessia(p.segundo, p.sentido) for p in contador.passagens]
    placar = avaliar(gabarito, contados, TOLERANCIA_S).geral
    return placar.acertos, placar.inventados, placar.perdidos


def intervalo_por_cena(placares: list[Placar], taxa: str, sorteios: int = 2000) -> list[float]:
    """Intervalo de 95% sorteando cenas inteiras, e não veículos.

    Veículos da mesma cena dividem a luz, o ruído e o trânsito. Tratá-los como
    independentes daria um intervalo estreito demais.
    """
    gerador = np.random.default_rng(1)
    medidas = []
    for _ in range(sorteios):
        escolha = gerador.integers(0, len(placares), len(placares))
        valor = getattr(sum((placares[i] for i in escolha), Placar(0, 0, 0)), taxa)
        medidas.append(1.0 if valor is None else valor)
    return [round(float(v), 4) for v in np.percentile(medidas, (2.5, 97.5))]


def medir(cenas: int, processos: int) -> dict[str, object]:
    medidas: dict[str, dict[str, object]] = {}
    with ProcessPoolExecutor(processos) as trabalhadores:
        for chave, condicao in CONDICOES.items():
            pontos = []
            for valor in condicao.valores:
                tarefas = [
                    trabalhadores.submit(medir_cena, chave, valor, PRIMEIRA_SEMENTE + i)
                    for i in range(cenas)
                ]
                placares = [Placar(*t.result()) for t in tarefas]
                total = sum(placares, Placar(0, 0, 0))
                pontos.append(
                    {
                        'valor': valor,
                        'passaram': total.acertos + total.perdidos,
                        'acertos': total.acertos,
                        'perdidos': total.perdidos,
                        'inventados': total.inventados,
                        'cobertura': round(total.cobertura or 0.0, 4),
                        'cobertura_ic95': intervalo_por_cena(placares, 'cobertura'),
                        'precisao': round(total.precisao or 0.0, 4),
                        'precisao_ic95': intervalo_por_cena(placares, 'precisao'),
                        'cenas_exatas': sum(not p.perdidos and not p.inventados for p in placares),
                    }
                )
                print(chave, valor, pontos[-1], flush=True)
            medidas[chave] = {'nome': condicao.nome, 'unidade': condicao.unidade, 'pontos': pontos}
    return {
        'versao': __version__,
        'cenas_por_ponto': cenas,
        'tolerancia_s': TOLERANCIA_S,
        'condicoes': medidas,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--cenas', type=int, default=30, help='cenas por ponto (padrão: 30)')
    parser.add_argument('--processos', type=int, default=4)
    parser.add_argument('--saida', type=Path, default=DESTINO)
    argumentos = parser.parse_args()
    resultado = medir(argumentos.cenas, argumentos.processos)
    argumentos.saida.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )


if __name__ == '__main__':
    main()
