import numpy as np

from software.demarcacao.vagas import Vaga
from software.deteccao.aparencia import assinatura, semelhanca
from software.deteccao.estado import EXCEDIDA, LIVRE, OCUPADA, EstadoVaga, MonitorVagas

FPS = 5
PASSO = 1 / FPS


def nova_vaga(id_="V01", tipo="carro", x=0):
    return Vaga(id_, tipo, [(x, 0), (x + 100, 0), (x + 100, 100), (x, 100)])


def simular(estado, sequencia, t0=0.0):
    """sequencia: lista de (tem_veiculo, quantidade de quadros). Retorna eventos e o t final."""
    eventos, t = [], t0
    for tem_veiculo, n in sequencia:
        for _ in range(n):
            ev = estado.atualizar(tem_veiculo, t)
            if ev:
                eventos.append(ev)
            t += PASSO
    return eventos, t


def estado_padrao(limite_s=7200):
    return EstadoVaga(nova_vaga(), segundos_para_ocupar=60, presenca_minima=0.8,
                      segundos_para_liberar=30, limite_s=limite_s)


def test_rf04_ocupa_apos_janela_datado_na_chegada():
    estado = estado_padrao()
    eventos, _ = simular(estado, [(False, 10), (True, 61 * FPS)])
    assert [e.status for e in eventos] == [OCUPADA]
    assert abs(eventos[0].t - 10 * PASSO) < 1e-9


def test_rf04_tolera_falhas_curtas_de_deteccao():
    estado = estado_padrao()
    # detectado em 4 de cada 5 quadros (80%), como um carro estacionado que "pisca"
    eventos, _ = simular(estado, [(True, 4), (False, 1)] * (65 * FPS // 5))
    assert [e.status for e in eventos] == [OCUPADA]
    assert eventos[0].t == 0


def test_rf04_veiculo_parado_no_semaforo_nao_ocupa():
    estado = estado_padrao()
    eventos, _ = simular(estado, [(True, 40 * FPS), (False, 60 * FPS), (True, 2 * FPS), (False, 60 * FPS)])
    assert eventos == []
    assert estado.status == LIVRE


def test_rf04_presenca_abaixo_do_minimo_nao_ocupa():
    estado = estado_padrao()
    # 70% dos quadros por 3 minutos
    eventos, _ = simular(estado, [(True, 7), (False, 3)] * (180 * FPS // 10))
    assert eventos == []


def test_rf07_libera_apos_tempo_minimo_e_registra_permanencia():
    estado = estado_padrao()
    # ocupa em t=0, fica 10 min, sai e fica vazia por 30 s
    eventos, _ = simular(estado, [(True, 10 * 60 * FPS), (False, 30 * FPS + 1)])
    assert [e.status for e in eventos] == [OCUPADA, LIVRE]
    assert abs(eventos[1].permanencia_s - 600) < 1e-6
    assert estado.permanencia(10_000) == 0


def test_rf07_falha_breve_de_deteccao_nao_zera_o_cronometro():
    estado = estado_padrao()
    eventos, _ = simular(estado, [(True, 61 * FPS), (False, 20 * FPS), (True, 100)])
    assert [e.status for e in eventos] == [OCUPADA]
    assert estado.status == OCUPADA


def test_rf07_deteccao_isolada_nao_adia_a_liberacao():
    # o carro sai e, no meio da contagem, uma detecção falsa aparece em um único quadro
    estado = estado_padrao()
    eventos, _ = simular(estado, [(True, 100 * FPS), (False, 20 * FPS), (True, 1), (False, 15 * FPS)])
    assert [e.status for e in eventos] == [OCUPADA, LIVRE]
    assert abs(eventos[1].t - 100) < 1e-6


def test_rf05_excedida_apos_limite():
    estado = estado_padrao(limite_s=120)  # limite reduzido para 2 minutos, como no plano de testes
    eventos, _ = simular(estado, [(True, 125 * FPS), (False, 31 * FPS)])
    assert [e.status for e in eventos] == [OCUPADA, EXCEDIDA, LIVRE]
    assert eventos[1].t == 120
    assert abs(eventos[2].permanencia_s - 125) < 1e-6


def test_rf06_contagem_por_tipo_e_um_veiculo_por_vaga():
    vagas = [nova_vaga("V01", "carro", 0), nova_vaga("V02", "carro", 100), nova_vaga("V03", "moto", 300)]
    monitor = MonitorVagas(vagas, segundos_para_ocupar=0, presenca_minima=1.0, segundos_para_liberar=30, limite_s=7200)
    # ponto na borda comum entre V01 e V02 ocupa só a primeira; ponto fora de todas é ignorado
    eventos = monitor.atualizar([(100, 50), (350, 50), (900, 900)], t=0)
    assert sorted(e.vaga.id for e in eventos) == ["V01", "V03"]
    assert monitor.contagem() == {"carro": (1, 2), "moto": (0, 1)}


CARRO_A, CARRO_B = np.array([1.0, -1.0, 1.0, -1.0]), np.array([1.0, 1.0, -1.0, -1.0])


def simular_carros(estado, trechos):
    """trechos: lista de (aparência do carro ou None se a vaga está vazia, segundos)."""
    eventos, t = [], 0.0
    for carro, segundos in trechos:
        for _ in range(segundos * FPS):
            ev = estado.atualizar(carro is not None, t, carro)
            if ev:
                eventos.append(ev)
            t += PASSO
    return eventos


def test_rf07_troca_rapida_de_carro_registra_duas_permanencias():
    eventos = simular_carros(estado_padrao(), [(CARRO_A, 600), (None, 20), (CARRO_B, 580), (None, 31)])
    assert [e.status for e in eventos] == [OCUPADA, LIVRE, OCUPADA, LIVRE]
    assert [round(e.t) for e in eventos] == [0, 600, 620, 1200]
    assert [round(e.permanencia_s) for e in eventos] == [0, 600, 0, 580]


def test_rf07_mesmo_carro_apos_falha_de_deteccao_mantem_a_permanencia():
    eventos = simular_carros(estado_padrao(), [(CARRO_A, 600), (None, 20), (CARRO_A, 580), (None, 31)])
    assert [e.status for e in eventos] == [OCUPADA, LIVRE]
    assert round(eventos[1].permanencia_s) == 1200


def test_rf07_obstrucao_breve_na_volta_nao_conta_como_troca():
    # algo diferente aparece por 1 s depois da falha (um carro passando na frente) e o mesmo carro continua lá
    eventos = simular_carros(estado_padrao(), [(CARRO_A, 600), (None, 20), (CARRO_B, 1), (CARRO_A, 100)])
    assert [e.status for e in eventos] == [OCUPADA]


def test_rf05_troca_rapida_nao_gera_alerta_de_limite_falso():
    # dois carros de 100 s cada, com limite de 120 s: nenhum dos dois estourou
    eventos = simular_carros(estado_padrao(limite_s=120), [(CARRO_A, 100), (None, 20), (CARRO_B, 100)])
    assert [e.status for e in eventos] == [OCUPADA, LIVRE, OCUPADA]


def test_rf07_monitor_compara_o_veiculo_mais_proximo_do_centro_da_vaga():
    monitor = MonitorVagas([nova_vaga()], segundos_para_ocupar=0, presenca_minima=1.0,
                           segundos_para_liberar=30, limite_s=7200)
    monitor.atualizar([(95, 95), (50, 50)], 0, [CARRO_B, CARRO_A])
    assert monitor.atualizar([], 1) == []
    assert monitor.atualizar([], 8) == []
    assert monitor.atualizar([(50, 50)], 11, [CARRO_B]) == []  # em verificacao
    for t in (12, 13, 14, 15):
        assert monitor.atualizar([(50, 50)], t, [CARRO_B]) == []
    assert [e.status for e in monitor.atualizar([(50, 50)], 16, [CARRO_B])] == [LIVRE]


def test_assinatura_ignora_a_luz_e_distingue_outro_carro():
    gerador = np.random.default_rng(0)
    carro, outro = (gerador.integers(0, 200, (60, 100, 3), dtype=np.uint8) for _ in range(2))
    a = assinatura(carro, 0, 0, 100, 60)
    assert semelhanca(a, assinatura(carro + 40, 0, 0, 100, 60)) > 0.99
    assert semelhanca(a, assinatura(outro, 0, 0, 100, 60)) < 0.5
    assert assinatura(carro, 200, 200, 300, 260) is None


def test_rf07_troca_durante_queda_de_sinal_tambem_e_percebida():
    estado = estado_padrao()
    simular(estado, [(False, 0)])
    for t in range(0, 101):
        estado.atualizar(True, float(t), CARRO_A)
    # sem nenhum quadro entre 100 s e 400 s; na volta há outro carro na vaga
    eventos = [e for t in range(400, 411) if (e := estado.atualizar(True, float(t), CARRO_B))]
    assert [(e.status, e.t, e.permanencia_s) for e in eventos] == [(LIVRE, 100, 100)]


def test_rf04_queda_de_sinal_nao_confirma_ocupacao_sozinha():
    estado = estado_padrao()
    estado.atualizar(True, 0.0)  # um carro passando antes da queda
    assert estado.atualizar(True, 300.0) is None  # outro passando depois
    assert estado.status == LIVRE
