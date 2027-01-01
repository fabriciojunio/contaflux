"""Manter a identidade de cada objeto entre quadros.

Detectar não basta para contar. Sem identidade, o mesmo carro seria contado
uma vez por quadro em que aparece, e um vídeo de trinta quadros por segundo
daria trinta carros para cada carro que passou.

O rastreador liga as detecções de um quadro às do quadro anterior por
proximidade do centro. É simples de propósito: numa cena de câmera fixa, entre
dois quadros consecutivos, um objeto se desloca pouco, e o candidato mais
próximo é quase sempre o mesmo objeto.

O "quase" mora na via de mão dupla. Quando dois veículos se cruzam, as duas
manchas viram uma só, com o centro no meio do caminho entre eles. Ligada por
proximidade, essa mancha era herdada por um dos dois e o outro sumia sem ser
contado. Por isso cada alvo lembra o próprio ritmo: enquanto estão juntos, cada
um segue na posição prevista, e na separação cada mancha volta ao seu dono.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from contaflux.deteccao import Deteccao

FOLGA_DA_PREVISAO = 0.5
"""Parte da distância máxima aceita de quem já tem ritmo conhecido.

A distância máxima cobre o quanto um veículo anda entre dois quadros. Quando a
previsão já desconta esse movimento, sobra só o erro dela. Usar a distância
inteira deixava o carro que saía pela borda passar a identidade para o que
entrava na faixa ao lado, e o segundo cruzava a linha como já contado."""

PONTOS_PARA_PREVER = 4
"""Com menos pontos que isso, o passo é ruído da caixa e não movimento."""

PASSOS_LEMBRADOS = 10
"""Passado curto: o suficiente para a mediana, e recente para seguir freadas."""

ESPERA_ENCOBERTO = 3
"""Por quantas tolerâncias de sumiço vale prever. Depois disso alguém parou, e
continuar empurrando o alvo inventaria uma travessia."""

DIFERENCA_DE_PASSO = 2.0
"""Pixels por quadro que separam dois veículos de dois pedaços do mesmo.

Um caminhão pode aparecer partido em duas manchas. Os pedaços andam juntos, e
tratá-los como dois veículos encobertos contaria o caminhão duas vezes."""


@dataclass
class Alvo:
    """Um objeto acompanhado ao longo do tempo."""

    identificador: int
    centro: tuple[float, float]
    caixa: tuple[int, int, int, int]
    trajetoria: list[tuple[float, float]] = field(default_factory=list)
    indices: list[int] = field(default_factory=list)
    """Em que quadro cada ponto da trajetória foi visto.

    Guardado separadamente porque a trajetória tem buracos: quando o objeto
    passa atrás de outro, ele some por alguns quadros e volta. Supor que os
    pontos são consecutivos faria a estimativa de velocidade errar exatamente
    nos casos em que ela mais importa, que são os de trânsito carregado.
    """

    sumido_ha: int = 0
    contado: bool = False
    quadros_visto: int = 1
    area: int = 0
    classe: str = ''
    """Tipo do veículo, quando o detector informa. Vazio com subtração de fundo."""

    encoberto_ha: int = 0
    """Há quantos quadros a posição é prevista, por estar junto de outro veículo."""

    @property
    def passo(self) -> tuple[float, float] | None:
        """Quanto o alvo anda por quadro, ou None se ainda é cedo para dizer.

        É a mediana dos últimos passos. Uma média deixaria um único salto da
        caixa, comum quando dois veículos se encostam, estragar a previsão.
        """
        if len(self.trajetoria) < PONTOS_PARA_PREVER or len(self.indices) != len(self.trajetoria):
            return None
        pontos = np.array(self.trajetoria[-PASSOS_LEMBRADOS:], dtype=float)
        quadros = np.diff(self.indices[-PASSOS_LEMBRADOS:])
        if (quadros <= 0).any():
            return None
        dx, dy = np.median(np.diff(pontos, axis=0) / quadros[:, None], axis=0)
        return (float(dx), float(dy))

    def previsto(self, indice: int) -> tuple[float, float]:
        """Onde o alvo deve estar no quadro dado, se seguir no mesmo ritmo."""
        passo = self.passo
        if passo is None:
            return self.centro
        x, y = self.trajetoria[-1]
        decorridos = indice - self.indices[-1]
        return (x + passo[0] * decorridos, y + passo[1] * decorridos)

    @property
    def deslocamento(self) -> tuple[float, float]:
        """Direção do movimento, medida entre o início e o fim da trajetória."""
        if len(self.trajetoria) < 2:
            return (0.0, 0.0)
        inicio = self.trajetoria[0]
        fim = self.trajetoria[-1]
        return (fim[0] - inicio[0], fim[1] - inicio[1])


class Rastreador:
    """Associa detecções a alvos por proximidade."""

    def __init__(
        self,
        distancia_maxima: float = 80.0,
        tolerancia_sumico: int = 12,
        historico_trajetoria: int = 40,
    ) -> None:
        """
        `distancia_maxima` é o quanto um objeto pode ter andado entre dois
        quadros e ainda ser considerado o mesmo. Muito baixo e um veículo rápido
        vira dois; muito alto e dois veículos próximos trocam de identidade.

        `tolerancia_sumico` mantém o alvo vivo por alguns quadros depois de ele
        desaparecer. Objeto passando atrás de poste ou de outro veículo some por
        um instante, e sem essa memória ele voltaria como um alvo novo, sendo
        contado duas vezes.
        """
        self.distancia_maxima = distancia_maxima
        self.tolerancia_sumico = tolerancia_sumico
        self.historico_trajetoria = historico_trajetoria
        self.alvos: dict[int, Alvo] = {}
        self._proximo_id = 1

    def atualizar(self, deteccoes: list[Deteccao], indice: int = 0) -> dict[int, Alvo]:
        """Consome as detecções de um quadro e devolve os alvos vivos."""
        if not self.alvos:
            for deteccao in deteccoes:
                self._criar(deteccao, indice)
            return self.alvos

        ids = list(self.alvos)
        if not deteccoes:
            self._envelhecer(set())
            return self.alvos

        previstos = {i: self.alvos[i].previsto(indice) for i in ids}
        encobertos, ocupadas = self._encobertos(deteccoes, previstos)
        for identificador in encobertos:
            self._seguir_no_ritmo(self.alvos[identificador], previstos[identificador])

        # Matriz de distâncias entre onde cada alvo deve estar e cada detecção.
        centros_alvos = np.array([previstos[i] for i in ids], dtype=float)
        centros_novos = np.array([d.centro for d in deteccoes], dtype=float)
        distancias = np.linalg.norm(
            centros_alvos[:, None, :] - centros_novos[None, :, :], axis=2
        )
        alcance = [
            self.distancia_maxima * (1.0 if self.alvos[i].passo is None else FOLGA_DA_PREVISAO)
            for i in ids
        ]

        # Associação gulosa pelo par mais próximo. O algoritmo húngaro daria o
        # ótimo global, e não compensa aqui: com poucos objetos em cena os
        # resultados coincidem, e o guloso é bem mais simples de acompanhar.
        usados_alvos = {i for i, chave in enumerate(ids) if chave in encobertos}
        usadas_deteccoes = set(ocupadas)

        while True:
            candidata = None
            menor = float('inf')
            for i in range(len(ids)):
                if i in usados_alvos:
                    continue
                for j in range(len(deteccoes)):
                    if j in usadas_deteccoes:
                        continue
                    if distancias[i][j] < min(menor, alcance[i]):
                        menor = distancias[i][j]
                        candidata = (i, j)
            if candidata is None:
                break

            i, j = candidata
            usados_alvos.add(i)
            usadas_deteccoes.add(j)
            self._mover(self.alvos[ids[i]], deteccoes[j], indice)

        for j, deteccao in enumerate(deteccoes):
            if j not in usadas_deteccoes:
                self._criar(deteccao, indice)

        self._envelhecer({ids[i] for i in usados_alvos})
        return self.alvos

    def _encobertos(
        self, deteccoes: list[Deteccao], previstos: dict[int, tuple[float, float]]
    ) -> tuple[set[int], set[int]]:
        """Alvos que dividem uma mancha só, e as manchas divididas.

        Vale quando a posição prevista de dois ou mais alvos cai na mesma caixa e
        eles andam em ritmos diferentes.
        """
        limite = ESPERA_ENCOBERTO * self.tolerancia_sumico
        encobertos: set[int] = set()
        ocupadas: set[int] = set()

        for j, deteccao in enumerate(deteccoes):
            dentro = [
                (chave, passo)
                for chave, ponto in previstos.items()
                if chave not in encobertos
                and self.alvos[chave].encoberto_ha < limite
                and (passo := self.alvos[chave].passo) is not None
                and deteccao.contem(ponto)
            ]
            juntos = {
                chave
                for chave, passo in dentro
                if any(
                    abs(passo[0] - outro[0]) + abs(passo[1] - outro[1]) >= DIFERENCA_DE_PASSO
                    for _, outro in dentro
                )
            }
            if juntos:
                encobertos |= juntos
                ocupadas.add(j)
        return encobertos, ocupadas

    def _seguir_no_ritmo(self, alvo: Alvo, ponto: tuple[float, float]) -> None:
        """Move o alvo para onde ele deve estar, sem fingir que foi visto.

        A trajetória fica como está: posição prevista não pode entrar na conta
        da velocidade, porque ela é tirada da própria velocidade.
        """
        x, y, largura, altura = alvo.caixa
        dx, dy = ponto[0] - alvo.centro[0], ponto[1] - alvo.centro[1]
        alvo.caixa = (round(x + dx), round(y + dy), largura, altura)
        alvo.centro = ponto
        alvo.sumido_ha = 0
        alvo.encoberto_ha += 1

    def _criar(self, deteccao: Deteccao, indice: int = 0) -> None:
        alvo = Alvo(
            identificador=self._proximo_id,
            centro=deteccao.centro,
            caixa=deteccao.como_tupla(),
            trajetoria=[deteccao.centro],
            indices=[indice],
            area=deteccao.area,
            classe=deteccao.classe,
        )
        self.alvos[self._proximo_id] = alvo
        self._proximo_id += 1

    def _mover(self, alvo: Alvo, deteccao: Deteccao, indice: int = 0) -> None:
        alvo.centro = deteccao.centro
        alvo.caixa = deteccao.como_tupla()
        alvo.trajetoria.append(deteccao.centro)
        alvo.indices.append(indice)
        if len(alvo.trajetoria) > self.historico_trajetoria:
            alvo.trajetoria.pop(0)
            alvo.indices.pop(0)
        alvo.sumido_ha = 0
        alvo.encoberto_ha = 0
        alvo.quadros_visto += 1
        # A área mediana ao longo da vida é mais estável que a de um quadro só,
        # e é o que a classificação por porte usa. Guardar a maior vista serve
        # ao mesmo fim sem precisar manter a lista inteira: o objeto aparece
        # recortado ao entrar e ao sair do quadro, e é no meio que ele tem o
        # tamanho verdadeiro.
        alvo.area = max(alvo.area, deteccao.area)
        # A classe do detector pode oscilar entre quadros, sobretudo quando o
        # veículo está longe. Manter a última reconhecida, e não sobrescrever
        # com vazio, evita que um quadro ruim apague o que já se sabia.
        if deteccao.classe:
            alvo.classe = deteccao.classe

    def _envelhecer(self, atualizados: set[int]) -> None:
        for identificador in list(self.alvos):
            if identificador in atualizados:
                continue
            alvo = self.alvos[identificador]
            alvo.sumido_ha += 1
            if alvo.sumido_ha > self.tolerancia_sumico:
                del self.alvos[identificador]

    def reiniciar(self) -> None:
        self.alvos.clear()
        self._proximo_id = 1
