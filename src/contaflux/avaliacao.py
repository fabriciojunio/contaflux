"""Comparar a contagem com um gabarito, passagem por passagem.

O total sozinho engana. Um contador que perde três carros e inventa outros três
acerta o total e erra seis vezes. Aqui cada passagem contada é ligada a no máximo
uma do gabarito, no mesmo sentido e perto no tempo. O que sobra de um lado é
veículo inventado; o que sobra do outro é veículo perdido.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from math import isfinite, sqrt
from pathlib import Path
from statistics import median

TOLERANCIA_S = 1.0
"""Distância no tempo para duas passagens serem a mesma.

Um segundo cobre a diferença entre a pessoa apertar a tecla e o centro da caixa
cruzar a linha. Precisa ser escolhida antes de olhar o resultado."""


@dataclass(frozen=True, slots=True)
class Travessia:
    segundo: float
    sentido: str


@dataclass(frozen=True, slots=True)
class Placar:
    """Acertos e erros de um grupo de passagens."""

    acertos: int
    inventados: int
    perdidos: int

    @property
    def precisao(self) -> float | None:
        """Do que foi contado, quanto existiu. None quando nada foi contado."""
        return _razao(self.acertos, self.acertos + self.inventados)

    @property
    def cobertura(self) -> float | None:
        """Do que passou, quanto foi contado. None quando nada passou."""
        return _razao(self.acertos, self.acertos + self.perdidos)

    @property
    def erro_do_total(self) -> int:
        return self.inventados - self.perdidos

    def __add__(self, outro: Placar) -> Placar:
        return Placar(
            self.acertos + outro.acertos,
            self.inventados + outro.inventados,
            self.perdidos + outro.perdidos,
        )


@dataclass
class Avaliacao:
    por_sentido: dict[str, Placar]
    tolerancia_s: float
    atrasos: list[float] = field(default_factory=list)
    inventados: list[Travessia] = field(default_factory=list)
    perdidos: list[Travessia] = field(default_factory=list)

    @property
    def geral(self) -> Placar:
        return sum(self.por_sentido.values(), Placar(0, 0, 0))

    @property
    def atraso_mediano_s(self) -> float | None:
        """Positivo quando a contagem acontece depois do gabarito."""
        return median(self.atrasos) if self.atrasos else None

    def resumo(self) -> str:
        geral = self.geral
        linhas = [f'Conferência passagem por passagem (tolerância de {self.tolerancia_s:g} s)']
        for nome, placar in [*sorted(self.por_sentido.items()), ('geral', geral)]:
            linhas.append(
                f'  {nome}: {placar.acertos} certos, {placar.perdidos} perdidos, '
                f'{placar.inventados} inventados'
            )
        for nome, valor, total in (
            ('Precisão', geral.precisao, geral.acertos + geral.inventados),
            ('Cobertura', geral.cobertura, geral.acertos + geral.perdidos),
        ):
            if valor is not None:
                baixo, alto = intervalo_de_wilson(geral.acertos, total)
                linhas.append(f'{nome}: {valor:.1%} (entre {baixo:.1%} e {alto:.1%})')
        if geral.erro_do_total == 0 and geral.inventados:
            linhas.append('O total bate, mas só porque os erros se cancelam.')
        for titulo, lista in (('Perdidos', self.perdidos), ('Inventados', self.inventados)):
            if lista:
                onde = ', '.join(f'{t.segundo:.1f} s' for t in lista)
                linhas.append(f'{titulo} em: {onde}')
        return '\n'.join(linhas)

    def como_dicionario(self) -> dict[str, object]:
        geral = self.geral
        return {
            'tolerancia_s': self.tolerancia_s,
            'acertos': geral.acertos,
            'perdidos': geral.perdidos,
            'inventados': geral.inventados,
            'precisao': geral.precisao,
            'cobertura': geral.cobertura,
            'atraso_mediano_s': self.atraso_mediano_s,
            'perdidos_em': [t.segundo for t in self.perdidos],
            'inventados_em': [t.segundo for t in self.inventados],
        }


def _razao(parte: int, todo: int) -> float | None:
    return parte / todo if todo else None


def intervalo_de_wilson(acertos: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de 95% para uma proporção.

    A conta mais conhecida, média mais ou menos desvio, devolve "100% com erro
    zero" quando todos acertam. Com dez veículos, isso não é verdade: o de Wilson
    diz entre 72% e 100%.
    """
    if total <= 0:
        raise ValueError('O intervalo precisa de pelo menos uma observação.')
    p = acertos / total
    base = 1 + z * z / total
    meio = (p + z * z / (2 * total)) / base
    metade = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / base
    return (max(0.0, meio - metade), min(1.0, meio + metade))


def casar(
    gabarito: list[float], contados: list[float], tolerancia: float
) -> list[tuple[int, int]]:
    """Pares de posições que ligam o máximo de passagens, com o menor desvio.

    Ligar cada uma à mais próxima parece bastar e não basta: em trânsito denso, a
    primeira pode tomar o par da segunda e deixar as duas erradas. Com as listas
    em ordem de tempo, o melhor casamento nunca cruza, e dá para achá-lo
    comparando prefixos.
    """
    n, m = len(gabarito), len(contados)
    melhor = [[(0, 0.0)] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            opcoes = [melhor[i - 1][j], melhor[i][j - 1]]
            desvio = abs(gabarito[i - 1] - contados[j - 1])
            if desvio <= tolerancia:
                formados, soma = melhor[i - 1][j - 1]
                opcoes.append((formados + 1, soma - desvio))
            melhor[i][j] = max(opcoes)

    pares: list[tuple[int, int]] = []
    i, j = n, m
    while i and j:
        if melhor[i][j] == melhor[i - 1][j]:
            i -= 1
        elif melhor[i][j] == melhor[i][j - 1]:
            j -= 1
        else:
            i, j = i - 1, j - 1
            pares.append((i, j))
    return pares[::-1]


def avaliar(
    gabarito: list[Travessia], contados: list[Travessia], tolerancia_s: float = TOLERANCIA_S
) -> Avaliacao:
    if not isfinite(tolerancia_s) or tolerancia_s < 0:
        raise ValueError('A tolerância precisa ser um número de segundos, zero ou mais.')

    avaliacao = Avaliacao({}, tolerancia_s)
    for sentido in sorted({t.sentido for t in [*gabarito, *contados]}):
        certos = sorted((t for t in gabarito if t.sentido == sentido), key=lambda t: t.segundo)
        vistos = sorted((t for t in contados if t.sentido == sentido), key=lambda t: t.segundo)
        pares = casar([t.segundo for t in certos], [t.segundo for t in vistos], tolerancia_s)
        achados, usados = {i for i, _ in pares}, {j for _, j in pares}

        avaliacao.por_sentido[sentido] = Placar(
            len(pares), len(vistos) - len(pares), len(certos) - len(pares)
        )
        avaliacao.atrasos += [vistos[j].segundo - certos[i].segundo for i, j in pares]
        avaliacao.perdidos += [t for i, t in enumerate(certos) if i not in achados]
        avaliacao.inventados += [t for j, t in enumerate(vistos) if j not in usados]
    return avaliacao


def ler_travessias(caminho: str | Path) -> list[Travessia]:
    """Lê um CSV com as colunas `segundo` e `sentido`.

    É um pedaço do CSV que o próprio programa grava, então dá para partir dele:
    conta, abre na planilha, corrige o que estiver errado e usa como gabarito.
    """
    try:
        texto = Path(caminho).read_text(encoding='utf-8-sig')
    except OSError as erro:
        raise ValueError(f'Não foi possível abrir o gabarito: {caminho}') from erro
    with io.StringIO(texto) as arquivo:
        leitor = csv.DictReader(arquivo)
        faltando = {'segundo', 'sentido'} - set(leitor.fieldnames or ())
        if faltando:
            raise ValueError(f'{caminho}: falta a coluna {", ".join(sorted(faltando))}.')
        travessias = []
        for numero, linha in enumerate(leitor, start=2):
            try:
                segundo = float((linha['segundo'] or '').replace(',', '.'))
            except ValueError as erro:
                raise ValueError(f'{caminho}, linha {numero}: segundo inválido.') from erro
            sentido = (linha['sentido'] or '').strip()
            if not isfinite(segundo) or segundo < 0 or not sentido:
                raise ValueError(f'{caminho}, linha {numero}: passagem incompleta.')
            travessias.append(Travessia(segundo, sentido))
    return travessias
