"""A fita de chegada: o vídeo inteiro visto só pela linha de contagem.

Em corrida, a foto de chegada não é uma foto. É uma câmera que só enxerga a linha
e vai colando o que passa por ela, uma coluna por instante. O resultado mostra
todo mundo na ordem em que chegou.

Aqui é a mesma ideia. De cada quadro sai uma coluna de pontos, os que estão em
cima da linha, e as colunas lado a lado viram uma imagem em que cada veículo
aparece uma vez. Conferir a contagem deixa de ser assistir ao vídeo e passa a ser
contar figuras numa tira.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from contaflux.contagem import Linha

ALTURA_DA_REGUA = 24
CINZA_DA_REGUA = (40, 40, 40)
COR_DA_MARCA = (60, 200, 240)
COR_DO_TEXTO = (235, 235, 235)


class Fita:
    """Junta uma coluna por quadro e desenha a tira no fim."""

    def __init__(self, linha: Linha, fps: float) -> None:
        if fps <= 0:
            raise ValueError('A taxa de quadros precisa ser positiva.')
        self.fps = fps
        pontos = max(2, int(round(linha.comprimento)))
        # O remap lê entre pixels, então a linha inclinada não sai serrilhada.
        self._xs = np.linspace(linha.x1, linha.x2, pontos, dtype=np.float32)[:, None]
        self._ys = np.linspace(linha.y1, linha.y2, pontos, dtype=np.float32)[:, None]
        self._colunas: list[np.ndarray] = []

    def __len__(self) -> int:
        return len(self._colunas)

    def acrescentar(self, quadro: np.ndarray) -> None:
        self._colunas.append(cv2.remap(quadro, self._xs, self._ys, cv2.INTER_LINEAR))

    def imagem(self, marcas: list[int] | None = None) -> np.ndarray:
        """A tira, com um traço em cada quadro em que houve contagem.

        Figura sem traço é veículo perdido. Traço sem figura é veículo inventado.
        """
        if not self._colunas:
            raise ValueError('Nenhum quadro foi acrescentado à fita.')
        tira = np.hstack(self._colunas)
        regua = np.full((ALTURA_DA_REGUA, tira.shape[1], 3), CINZA_DA_REGUA, np.uint8)
        for segundo in range(int(len(self) / self.fps) + 1):
            x = int(segundo * self.fps)
            maior = segundo % 5 == 0
            cv2.line(regua, (x, 0), (x, 8 if maior else 4), COR_DO_TEXTO, 1)
            if maior:
                cv2.putText(
                    regua,
                    f'{segundo}s',
                    (x + 3, 18),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.4,
                    COR_DO_TEXTO,
                    1,
                )
        for quadro in marcas or ():
            if not 0 <= quadro < len(self):
                raise ValueError(f'Marca fora da fita: quadro {quadro}.')
            cv2.line(tira, (quadro, 0), (quadro, tira.shape[0]), COR_DA_MARCA, 1)
        return np.vstack([tira, regua])

    def salvar(self, caminho: str | Path, marcas: list[int] | None = None) -> Path:
        destino = Path(caminho)
        destino.parent.mkdir(parents=True, exist_ok=True)
        # imencode e não imwrite: no Windows o imwrite falha calado quando o
        # caminho tem acento.
        certo, dados = cv2.imencode('.png', self.imagem(marcas))
        if not certo:
            raise ValueError('Não foi possível montar a imagem da fita.')
        destino.write_bytes(dados.tobytes())
        return destino
