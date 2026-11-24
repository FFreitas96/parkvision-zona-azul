import pytest

from software.demarcacao.vagas import Vaga, carregar_vagas, salvar_vagas


def criar_vagas(n=15):
    return [Vaga(f"V{i:02d}", "moto" if i % 4 == 0 else "carro",
                 [(10 * i, 100), (10 * i + 8, 100), (10 * i + 9, 150), (10 * i - 1, 150)]) for i in range(1, n + 1)]


def test_rf01_salvar_e_reabrir_mantem_os_15_poligonos(tmp_path):
    vagas = criar_vagas()
    caminho = tmp_path / "vagas.json"
    salvar_vagas(caminho, vagas, 1280, 720)
    assert carregar_vagas(caminho) == vagas


def test_reescala_quando_a_resolucao_do_video_muda(tmp_path):
    caminho = tmp_path / "vagas.json"
    salvar_vagas(caminho, [Vaga("V01", "carro", [(100, 100), (200, 100), (200, 200)])], 1280, 720)
    [vaga] = carregar_vagas(caminho, 1920, 1080)
    assert vaga.pontos == [(150, 150), (300, 150), (300, 300)]


def test_ponto_dentro_fora_e_na_borda():
    vaga = Vaga("V01", "carro", [(0, 0), (100, 0), (100, 100), (0, 100)])
    assert vaga.contem(50, 50)
    assert vaga.contem(100, 50)
    assert not vaga.contem(150, 50)


def test_rejeita_tipo_invalido_e_poligono_degenerado():
    with pytest.raises(ValueError):
        Vaga("V01", "caminhao", [(0, 0), (1, 0), (1, 1)])
    with pytest.raises(ValueError):
        Vaga("V01", "carro", [(0, 0), (1, 0)])


def test_rejeita_ids_repetidos(tmp_path):
    caminho = tmp_path / "vagas.json"
    v = Vaga("V01", "carro", [(0, 0), (1, 0), (1, 1)])
    salvar_vagas(caminho, [v, v], 10, 10)
    with pytest.raises(ValueError):
        carregar_vagas(caminho)
