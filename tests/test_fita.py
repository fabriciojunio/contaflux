"""A fita de chegada."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from contaflux.contagem import Linha
from contaflux.fita import ALTURA_DA_REGUA, COR_DA_MARCA, Fita


def quadro_com_faixa(x0, x1, cor=(0, 0, 255)):
    imagem = np.zeros((100, 200, 3), np.uint8)
    imagem[40:60, x0:x1] = cor
    return imagem


def test_uma_coluna_por_quadro():
    fita = Fita(Linha(100, 0, 100, 99), fps=25)
    for _ in range(7):
        fita.acrescentar(quadro_com_faixa(0, 0))
    assert len(fita) == 7
    assert fita.imagem().shape == (99 + ALTURA_DA_REGUA, 7, 3)


def test_so_aparece_quem_esta_em_cima_da_linha():
    """O retângulo anda 10 pixels por quadro e cobre a linha em três deles."""
    fita = Fita(Linha(100, 0, 100, 99), fps=25)
    for i in range(12):
        fita.acrescentar(quadro_com_faixa(40 + 10 * i, 70 + 10 * i))
    vermelho = fita.imagem()[50, :, 2] > 200
    assert list(np.flatnonzero(vermelho)) == [4, 5, 6]


def test_linha_inclinada_le_os_pontos_certos():
    imagem = np.zeros((100, 100, 3), np.uint8)
    cv2.line(imagem, (0, 0), (99, 99), (255, 255, 255), 3)
    fita = Fita(Linha(0, 0, 99, 99), fps=25)
    fita.acrescentar(imagem)
    assert fita.imagem()[:-ALTURA_DA_REGUA].min() > 200


def test_marca_fica_na_coluna_da_contagem():
    fita = Fita(Linha(100, 0, 100, 99), fps=25)
    for _ in range(10):
        fita.acrescentar(quadro_com_faixa(0, 0))
    tira = fita.imagem([6])
    assert tuple(tira[10, 6]) == COR_DA_MARCA
    assert tuple(tira[10, 5]) == (0, 0, 0)


@pytest.mark.parametrize('quadro', [-1, 3])
def test_marca_fora_da_fita_e_erro(quadro):
    fita = Fita(Linha(0, 0, 0, 50), fps=25)
    for _ in range(3):
        fita.acrescentar(quadro_com_faixa(0, 0))
    with pytest.raises(ValueError, match='fora da fita'):
        fita.imagem([quadro])


def test_fita_vazia_e_taxa_invalida_sao_recusadas():
    with pytest.raises(ValueError, match='Nenhum quadro'):
        Fita(Linha(0, 0, 0, 50), fps=25).imagem()
    with pytest.raises(ValueError, match='taxa de quadros'):
        Fita(Linha(0, 0, 0, 50), fps=0)


def test_salva_em_pasta_com_acento(tmp_path):
    fita = Fita(Linha(100, 0, 100, 99), fps=25)
    fita.acrescentar(quadro_com_faixa(0, 0))
    destino = fita.salvar(tmp_path / 'conferência' / 'via.png')
    assert destino.read_bytes()[:4] == b'\x89PNG'
