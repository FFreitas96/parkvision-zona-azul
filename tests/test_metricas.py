from datetime import datetime

import pandas as pd

from software.demarcacao.vagas import Vaga
from software.deteccao.estado import MonitorVagas
from software.metricas.registro import RegistroCSV
from software.metricas.resumo import gerar_resumo
from software.metricas.validacao import calcular_metricas, gerar_modelo, status_do_sistema


def sessao_simulada(tmp_path):
    """Sessão de 1 h, 1 quadro por segundo. V01 ocupada de 600 s a 1800 s;
    V02 ocupada de 0 s até o fim; V03 sempre livre."""
    vagas = [Vaga(f"V0{i}", "carro" if i < 3 else "moto", [(100 * i, 0), (100 * i + 90, 0), (100 * i + 90, 90)])
             for i in (1, 2, 3)]
    monitor = MonitorVagas(vagas, segundos_para_ocupar=0, presenca_minima=1.0, segundos_para_liberar=1, limite_s=7200)
    caminho = tmp_path / "eventos_teste.csv"
    registro = RegistroCSV(caminho, datetime(2026, 11, 3, 9, 0, 0))
    registro.inicio_sessao(monitor)
    mudancas = 0
    for t in range(3600):
        pontos = [(285, 5)]  # V02, ponto dentro do triângulo
        if 600 <= t < 1800:
            pontos.append((185, 5))  # V01
        for ev in monitor.atualizar(pontos, float(t)):
            registro.mudanca(ev)
            mudancas += 1
    registro.fim_sessao(monitor, 3600.0)
    registro.fechar()
    return pd.read_csv(caminho), mudancas


def test_rf08_cada_mudanca_gera_uma_linha(tmp_path):
    eventos, mudancas = sessao_simulada(tmp_path)
    assert mudancas == 3  # V02 ocupa, V01 ocupa, V01 libera
    linhas = eventos[eventos["evento"] == "mudanca"]
    assert len(linhas) == 3
    assert list(eventos.columns) == ["data_hora", "t_video_s", "evento", "vaga", "tipo", "status", "permanencia_s"]
    saida = linhas[linhas["status"] == "livre"].iloc[0]
    assert saida["vaga"] == "V01" and saida["permanencia_s"] == 1200.0
    assert saida["data_hora"] == "2026-11-03 09:30:00"


def test_rf09_resumo_ocupacao_e_permanencia(tmp_path):
    eventos, _ = sessao_simulada(tmp_path)
    resumo = gerar_resumo(eventos).set_index("vaga")
    assert resumo.loc["V01", "ocupacao_pct"] == round(100 * 1200 / 3600, 1)
    assert resumo.loc["V01", "permanencia_media_min"] == 20.0
    assert resumo.loc["V02", "ocupacao_pct"] == 100.0
    assert resumo.loc["V02", "permanencias"] == 1
    assert resumo.loc["V03", "ocupacao_pct"] == 0.0
    assert resumo.loc["V03", "permanencias"] == 0


def test_validacao_contra_contagem_manual(tmp_path):
    eventos, _ = sessao_simulada(tmp_path)
    modelo = gerar_modelo(eventos, intervalo_min=5)
    assert len(modelo) == 12 * 3  # 12 instantes (5 a 60 min) x 3 vagas
    assert modelo.iloc[0]["tempo_video"] == "00:05:00"

    # contagem manual "perfeita", exceto um erro proposital em V03 aos 5 min
    real = {"V01": lambda t: 600 <= t < 1800, "V02": lambda t: True, "V03": lambda t: t == 300}
    modelo["status"] = [("ocupada" if real[v](t) else "livre") for v, t in zip(modelo["vaga"], modelo["t_video_s"])]
    m = calcular_metricas(status_do_sistema(eventos, modelo))
    assert m["verificacoes"] == 36
    assert m["fn"] == 1 and m["fp"] == 0
    assert abs(m["acerto"] - 35 / 36) < 1e-9
    assert m["precisao_ocupada"] == 1.0
