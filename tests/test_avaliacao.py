"""A conferência passagem por passagem."""

from __future__ import annotations

import itertools

import pytest

from contaflux.avaliacao import (
    Placar,
    Travessia,
    avaliar,
    casar,
    intervalo_de_wilson,
    ler_travessias,
)


def ida(*segundos):
    return [Travessia(s, 'sentido A') for s in segundos]


def volta(*segundos):
    return [Travessia(s, 'sentido B') for s in segundos]


def test_contagem_perfeita():
    a = avaliar(ida(1, 5, 9), ida(1.1, 5.2, 9.1))
    assert a.geral == Placar(3, 0, 0)
    assert (a.geral.precisao, a.geral.cobertura) == (1.0, 1.0)
    assert a.atraso_mediano_s == pytest.approx(0.1)


def test_total_certo_nao_esconde_erro_que_se_cancela():
    """Perdeu um e inventou outro. O total bate e a conferência acusa os dois."""
    a = avaliar(ida(1, 5), ida(1, 20))
    assert a.geral == Placar(1, 1, 1)
    assert a.geral.erro_do_total == 0
    assert a.perdidos == ida(5) and a.inventados == ida(20)
    assert 'os erros se cancelam' in a.resumo()


def test_sentido_trocado_conta_como_dois_erros():
    a = avaliar(ida(3), volta(3))
    assert a.por_sentido == {'sentido A': Placar(0, 0, 1), 'sentido B': Placar(0, 1, 0)}


def test_mesma_passagem_contada_duas_vezes_so_vale_uma():
    assert avaliar(ida(4), ida(4.0, 4.2)).geral == Placar(1, 1, 0)


@pytest.mark.parametrize(('desvio', 'acertos'), [(0.99, 1), (1.0, 1), (1.01, 0)])
def test_tolerancia_e_inclusiva(desvio, acertos):
    assert avaliar(ida(10), ida(10 + desvio), 1.0).geral.acertos == acertos


@pytest.mark.parametrize('tolerancia', [-0.1, float('nan'), float('inf')])
def test_tolerancia_sem_sentido_e_recusada(tolerancia):
    with pytest.raises(ValueError, match='tolerância'):
        avaliar([], [], tolerancia)


def test_mais_proximo_primeiro_erraria_este_caso():
    """A contada em 1,8 está mais perto da segunda, e mesmo assim cabe à primeira."""
    assert casar([1.0, 2.0], [1.8, 2.9], 1.0) == [(0, 0), (1, 1)]


def test_entre_dois_casamentos_possiveis_fica_o_de_menor_desvio():
    assert casar([5.0], [4.2, 5.1, 5.9], 1.0) == [(0, 1)]


def forca_bruta(gabarito, contados, tolerancia):
    """Experimenta todos os casamentos. Só serve para conferir o outro."""
    menor = min(len(gabarito), len(contados))
    for tamanho in range(menor, 0, -1):
        somas = [
            sum(abs(gabarito[i] - contados[j]) for i, j in zip(escolha, ordem, strict=True))
            for escolha in itertools.combinations(range(len(gabarito)), tamanho)
            for ordem in itertools.permutations(range(len(contados)), tamanho)
            if all(
                abs(gabarito[i] - contados[j]) <= tolerancia
                for i, j in zip(escolha, ordem, strict=True)
            )
        ]
        if somas:
            return tamanho, min(somas)
    return 0, 0.0


def test_casamento_e_o_melhor_possivel(gerador):
    for _ in range(150):
        certos = sorted(gerador.uniform(0, 6, gerador.integers(0, 6)))
        vistos = sorted(gerador.uniform(0, 6, gerador.integers(0, 6)))
        pares = casar(certos, vistos, 0.8)
        soma = sum(abs(certos[i] - vistos[j]) for i, j in pares)
        quantos, menor = forca_bruta(certos, vistos, 0.8)
        assert len(pares) == quantos
        assert soma == pytest.approx(menor)
        assert len({i for i, _ in pares}) == len({j for _, j in pares}) == len(pares)


def test_sem_nada_dos_dois_lados_nao_ha_taxa():
    geral = avaliar([], []).geral
    assert geral.precisao is None and geral.cobertura is None


def test_wilson_confere_com_valor_de_referencia():
    """Valores da tabela de Newcombe (1998), método 3: 81 de 263 e 0 de 20."""
    assert intervalo_de_wilson(81, 263) == pytest.approx((0.2553, 0.3662), abs=1e-4)
    assert intervalo_de_wilson(0, 20) == pytest.approx((0.0, 0.1611), abs=1e-4)


def test_wilson_nao_promete_certeza_com_poucos_casos():
    baixo, alto = intervalo_de_wilson(10, 10)
    assert alto == pytest.approx(1.0)
    assert 0.70 < baixo < 0.75


def test_wilson_sem_observacao_e_erro():
    with pytest.raises(ValueError):
        intervalo_de_wilson(0, 0)


def test_le_o_csv_que_o_programa_grava(tmp_path):
    from contaflux.relatorio import Passagem, Relatorio

    relatorio = Relatorio('v', 100, 25.0, [Passagem(1, 30, 'sentido A', 1.2)])
    caminho = relatorio.salvar_csv(tmp_path / 'p.csv')
    assert ler_travessias(caminho) == ida(1.2)


def test_le_csv_salvo_por_planilha_em_portugues(tmp_path):
    """Vírgula decimal e marca de UTF-8 no começo, como a planilha grava."""
    caminho = tmp_path / 'g.csv'
    caminho.write_text('\ufeffsegundo,sentido\n"2,5", sentido A \n', encoding='utf-8')
    assert ler_travessias(caminho) == ida(2.5)


@pytest.mark.parametrize(
    ('conteudo', 'motivo'),
    [
        ('segundo\n1\n', 'sentido'),
        ('', 'segundo'),
        ('segundo,sentido\nabc,A\n', 'linha 2'),
        ('segundo,sentido\n1,A\n-3,A\n', 'linha 3'),
        ('segundo,sentido\n1,\n', 'linha 2'),
        ('segundo,sentido\nnan,A\n', 'linha 2'),
        ('segundo,sentido\n1\n', 'linha 2'),
    ],
)
def test_gabarito_com_problema_diz_onde(tmp_path, conteudo, motivo):
    caminho = tmp_path / 'g.csv'
    caminho.write_text(conteudo, encoding='utf-8')
    with pytest.raises(ValueError, match=motivo):
        ler_travessias(caminho)


def test_dicionario_serve_para_json():
    import json

    assert json.loads(json.dumps(avaliar(ida(1, 9), ida(1)).como_dicionario()))['perdidos_em'] == [
        9
    ]
