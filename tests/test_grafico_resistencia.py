"""O gráfico do estudo só pode mostrar o que está no arquivo medido."""

import importlib.util
import json
import re
from pathlib import Path
from xml.etree import ElementTree

import pytest

ESTUDOS = Path(__file__).parent.parent / 'estudos'


@pytest.fixture(scope='module')
def grafico():
    especificacao = importlib.util.spec_from_file_location('grafico', ESTUDOS / 'grafico.py')
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope='module')
def estudo():
    return json.loads((ESTUDOS / 'resistencia.json').read_text(encoding='utf-8'))


def test_desenho_publicado_sai_do_arquivo_medido(grafico, estudo):
    publicado = (ESTUDOS / 'resistencia.svg').read_text(encoding='utf-8')
    assert publicado == grafico.desenhar(estudo)


def test_svg_e_valido_e_tem_descricao(grafico, estudo):
    raiz = ElementTree.fromstring(grafico.desenhar(estudo))
    assert raiz.attrib['role'] == 'img'
    assert raiz.attrib['aria-label']


def test_cada_ponto_tem_as_duas_marcas(grafico, estudo):
    desenho = grafico.desenhar(estudo)
    pontos = sum(len(c['pontos']) for c in estudo['condicoes'].values())
    legenda = 1
    assert desenho.count('<circle') == pontos + legenda
    assert len(re.findall(r'<rect [^>]*width="10"', desenho)) == pontos + legenda


def test_nome_com_sinal_especial_nao_quebra_o_svg(grafico):
    ponto = {
        'valor': 1,
        'passaram': 8,
        'cobertura': 0.5,
        'cobertura_ic95': [0.4, 0.6],
        'precisao': 0.5,
        'precisao_ic95': [0.4, 0.6],
    }
    estudo = {
        'cenas_por_ponto': 1,
        'condicoes': {'x': {'nome': 'luz < 5 & sombra', 'unidade': '%', 'pontos': [ponto]}},
    }
    raiz = ElementTree.fromstring(grafico.desenhar(estudo))
    assert any('luz < 5 & sombra' in (e.text or '') for e in raiz.iter())


def test_numeros_do_estudo_sao_coerentes(estudo):
    for condicao in estudo['condicoes'].values():
        for p in condicao['pontos']:
            assert p['acertos'] + p['perdidos'] == p['passaram']
            assert p['cobertura'] == pytest.approx(p['acertos'] / p['passaram'], abs=1e-4)
            contados = p['acertos'] + p['inventados']
            assert p['precisao'] == pytest.approx(p['acertos'] / contados, abs=1e-4)
            assert p['cobertura_ic95'][0] <= p['cobertura'] <= p['cobertura_ic95'][1]
            assert p['precisao_ic95'][0] <= p['precisao'] <= p['precisao_ic95'][1]
