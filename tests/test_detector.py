import pytest

from software.deteccao.detector import ALTURA_BASE, Deteccao, ponto_na_caixa


def caixa():
    return Deteccao(100, 200, 300, 400, "carro", 0.9)


def test_padrao_e_o_centro_da_base():
    assert ALTURA_BASE == 1.0
    assert caixa().ponto_referencia() == (200, 400)


def test_altura_meia_e_o_centro_da_caixa():
    assert caixa().ponto_referencia(0.5) == (200, 300)


def test_altura_intermediaria():
    assert caixa().ponto_referencia(0.75) == (200, 350)


def test_ponto_na_caixa_igual_ao_da_deteccao():
    for altura in (1.0, 0.75, 0.5):
        assert ponto_na_caixa(100, 200, 300, 400, altura) == pytest.approx(caixa().ponto_referencia(altura))
