"""Desenha o resultado do estudo de resistência em SVG.

    python estudos/grafico.py

Lê estudos/resistencia.json e grava estudos/resistencia.svg. O desenho sai só do
arquivo medido: não há número escrito aqui.
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

ORIGEM = Path(__file__).with_name('resistencia.json')
DESTINO = ORIGEM.with_suffix('.svg')

FUNDO, TINTA, TINTA_FRACA, GRADE = '#ffffff', '#191919', '#666666', '#e4e4e4'
SERIES = (
    ('cobertura', 'cruzamentos encontrados', '#257de0', -5),
    ('precisao', 'contagens corretas', '#f47230', 5),
)
LARGURA, ALTURA = 900, 700
QUADRO_L, QUADRO_A = 350, 190
"""Área de plotagem de cada um dos quatro quadros."""
ROTULAR_ABAIXO_DE = 0.97
"""Perto de 100% a posição já diz tudo, e número em cima de número atrapalha."""


def texto(x: float, y: float, conteudo: str, **atributos: object) -> str:
    extras = ''.join(f' {k.replace("_", "-")}="{v}"' for k, v in atributos.items())
    return f'<text x="{x:.1f}" y="{y:.1f}"{extras}>{escape(conteudo)}</text>'


def em_porcento(valor: float) -> str:
    return f'{valor * 100:.0f}%'


def numero(valor: float) -> str:
    return f'{valor:g}'.replace('.', ',')


def marca(chave: str, x: float, y: float, cor: str) -> str:
    """Círculo e quadrado: quem não distingue as cores distingue as formas."""
    borda = f'fill="{cor}" stroke="{FUNDO}" stroke-width="2"'
    if chave == 'cobertura':
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" {borda}/>'
    return f'<rect x="{x - 5:.1f}" y="{y - 5:.1f}" width="10" height="10" rx="2" {borda}/>'


def quadro(condicao: dict, x0: float, y0: float) -> list[str]:
    pontos = condicao['pontos']
    passo = QUADRO_L / len(pontos)

    def no_x(i: int) -> float:
        return x0 + passo * (i + 0.5)

    def no_y(taxa: float) -> float:
        return y0 + QUADRO_A * (1 - taxa)

    partes = [texto(x0, y0 - 16, condicao['nome'], font_size=15, font_weight=600, fill=TINTA)]
    for taxa in (0, 0.25, 0.5, 0.75, 1):
        y = no_y(taxa)
        partes.append(
            f'<line x1="{x0}" x2="{x0 + QUADRO_L}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRADE}"/>'
        )
        partes.append(
            texto(
                x0 - 8, y + 4, em_porcento(taxa), font_size=11, fill=TINTA_FRACA, text_anchor='end'
            )
        )
    for i, ponto in enumerate(pontos):
        partes.append(
            texto(
                no_x(i),
                y0 + QUADRO_A + 18,
                numero(ponto['valor']),
                font_size=12,
                fill=TINTA,
                text_anchor='middle',
            )
        )
    partes.append(
        texto(
            x0 + QUADRO_L / 2,
            y0 + QUADRO_A + 36,
            condicao['unidade'],
            font_size=11,
            fill=TINTA_FRACA,
            text_anchor='middle',
        )
    )
    for chave, _, cor, desvio in SERIES:
        posicoes = [(no_x(i) + desvio, no_y(p[chave])) for i, p in enumerate(pontos)]
        linha = ' '.join(f'{x:.1f},{y:.1f}' for x, y in posicoes)
        partes.append(
            f'<polyline points="{linha}" fill="none" stroke="{cor}" stroke-width="2" stroke-linejoin="round"/>'
        )
        for (x, y), ponto in zip(posicoes, pontos, strict=True):
            menor, maior = ponto[f'{chave}_ic95']
            partes.append(
                f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{no_y(menor):.1f}" y2="{no_y(maior):.1f}" stroke="{cor}" stroke-width="2" stroke-opacity="0.45"/>'
            )
            partes.append(marca(chave, x, y, cor))
    for i, ponto in enumerate(pontos):
        baixos = [s for s in SERIES if ponto[s[0]] < ROTULAR_ABAIXO_DE]
        if len({ponto[s[0]] for s in baixos}) < len(baixos):
            baixos = baixos[:1]
        for chave, _, _, desvio in baixos:
            # À esquerda e abaixo do ponto a linha nunca passa, porque ela vem de cima.
            # No chão do gráfico o espaço livre fica à direita.
            no_chao = ponto[chave] < 0.15
            partes.append(
                texto(
                    no_x(i) + (16 if no_chao else desvio - 9),
                    no_y(ponto[chave]) + (-8 if no_chao else 16),
                    em_porcento(ponto[chave]),
                    font_size=12,
                    font_weight=600,
                    fill=TINTA,
                    text_anchor='start' if no_chao else 'end',
                )
            )
    return partes


def desenhar(estudo: dict) -> str:
    condicoes = list(estudo['condicoes'].values())
    veiculos = condicoes[0]['pontos'][0]['passaram']
    partes = [
        f'<rect width="{LARGURA}" height="{ALTURA}" rx="10" fill="{FUNDO}"/>',
        texto(58, 44, 'Até onde a contagem aguenta', font_size=22, font_weight=700, fill=TINTA),
        texto(
            58,
            68,
            f'{estudo["cenas_por_ponto"]} cenas e {veiculos} veículos simulados por ponto. '
            'Traço claro: intervalo de 95%, sorteando cenas inteiras.',
            font_size=13,
            fill=TINTA_FRACA,
        ),
    ]
    x = 64.0
    for chave, nome, cor, _ in SERIES:
        partes.append(marca(chave, x, 94, cor))
        partes.append(texto(x + 12, 98, nome, font_size=13, fill=TINTA))
        x += 40 + 7.2 * len(nome)
    for i, condicao in enumerate(condicoes):
        partes += quadro(condicao, 58 + (i % 2) * 440, 150 + (i // 2) * 285)
    descricao = (
        'Quatro gráficos com a parte dos cruzamentos encontrados e das contagens corretas '
        'conforme pioram o ruído, a luz e o espaço entre os veículos.'
    )
    corpo = '\n'.join(partes)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LARGURA} {ALTURA}" role="img" '
        f'aria-label="{descricao}" font-family="Segoe UI, Helvetica, Arial, sans-serif">\n'
        f'{corpo}\n</svg>\n'
    )


def main() -> None:
    estudo = json.loads(ORIGEM.read_text(encoding='utf-8'))
    DESTINO.write_text(desenhar(estudo), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
