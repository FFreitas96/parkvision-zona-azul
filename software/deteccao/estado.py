"""Regras de ocupação por vaga: filtro temporal e cronômetro de permanência (RF04, RF07).

Uma vaga livre fica ocupada quando há veículo em pelo menos `presenca_minima`
dos quadros processados nos últimos `segundos_para_ocupar` segundos. A janela
longa descarta veículos parados no trânsito, e a fração tolera as falhas curtas
de detecção de um carro estacionado.

Os tempos `t` são segundos de vídeo desde o início da sessão. Os eventos são
datados no momento efetivo da mudança (primeiro quadro com veículo na janela
que confirmou a ocupação, ou instante em que a vaga ficou vazia), e não no
momento em que o filtro confirmou. Assim a permanência gravada é a real.

Troca rápida de carro: se a vaga volta a ter veículo antes de ser liberada, mas
depois de `segundos_verificar_troca` vazia, a aparência é comparada pelos mesmos
`segundos_verificar_troca`. Se for outro carro, a permanência anterior é
encerrada no instante em que a vaga esvaziou e a nova começa na volta.

Detecção isolada: numa vaga ocupada, um único quadro com veículo não interrompe
a contagem de vaga vazia; são precisos dois quadros seguidos.

Queda de sinal: um intervalo sem quadros conta como ausência para a comparação
de aparência, e a janela de ocupação recomeça do zero.
"""

from collections import deque
from dataclasses import dataclass

import numpy as np

from software.demarcacao.vagas import Vaga
from software.deteccao.aparencia import semelhanca

LIVRE = "livre"
OCUPADA = "ocupada"
EXCEDIDA = "excedida"  # ocupada há mais que o limite regulamentar
PESO_NOVA_AMOSTRA = 0.05  # a referência muda devagar, para o carro saindo da vaga quase não alterá-la


@dataclass
class Evento:
    t: float
    vaga: Vaga
    status: str
    permanencia_s: float


class EstadoVaga:
    def __init__(self, vaga: Vaga, segundos_para_ocupar: float, presenca_minima: float,
                 segundos_para_liberar: float, limite_s: float,
                 semelhanca_minima: float = 0.6, segundos_verificar_troca: float = 5.0):
        self.vaga = vaga
        self.segundos_para_ocupar = segundos_para_ocupar
        self.presenca_minima = presenca_minima
        self.segundos_para_liberar = segundos_para_liberar
        self.limite_s = limite_s
        self.semelhanca_minima = semelhanca_minima
        self.segundos_verificar_troca = segundos_verificar_troca
        self.status = LIVRE
        self._referencia: np.ndarray | None = None  # aparência do carro estacionado
        self._saiu_em = 0.0
        self._visto_em = 0.0  # último quadro com veículo numa vaga ocupada ou em confirmação
        self._volta: list[tuple[float, bool, np.ndarray | None]] | None = None  # amostras em verificação
        self.inicio_ocupacao: float | None = None
        self._janela: deque[tuple[float, bool]] = deque()
        self._vazia_desde: float | None = None
        self._havia_veiculo = False  # no quadro anterior

    def permanencia(self, t: float) -> float:
        return 0.0 if self.inicio_ocupacao is None else t - self.inicio_ocupacao

    def atualizar(self, tem_veiculo: bool, t: float, aparencia: np.ndarray | None = None) -> Evento | None:
        ausente_ha = t - self._visto_em  # conta também o tempo sem nenhum quadro
        visto_em = self._visto_em
        havia_veiculo, self._havia_veiculo = self._havia_veiculo, tem_veiculo
        if tem_veiculo:
            self._visto_em = t

        if self.status == LIVRE:
            self._aprender(aparencia)
            return self._confirmar_ocupacao(tem_veiculo, t)

        if (tem_veiculo and aparencia is not None and self._referencia is not None
                and ausente_ha >= self.segundos_verificar_troca):
            self._saiu_em = visto_em if self._vazia_desde is None else self._vazia_desde
            self._volta = []
        if self._volta is not None:
            self._volta.append((t, tem_veiculo, aparencia))

        if not tem_veiculo:
            if self._vazia_desde is None:
                self._vazia_desde = t
            if t - self._vazia_desde >= self.segundos_para_liberar:
                fim = self._vazia_desde
                permanencia = fim - self.inicio_ocupacao
                self.status = LIVRE
                self.inicio_ocupacao = None
                self._vazia_desde = None
                self._referencia = None
                self._volta = None
                return Evento(fim, self.vaga, LIVRE, permanencia)
            return None

        if havia_veiculo:  # um quadro isolado costuma ser detecção falsa
            self._vazia_desde = None
        if self._volta is not None:
            if t - self._volta[0][0] < self.segundos_verificar_troca:
                return None  # ainda não se sabe se é o mesmo carro: nada de alerta de limite
            amostras, self._volta = self._volta, None
            semelhancas = [semelhanca(self._referencia, a) for _, _, a in amostras if a is not None]
            if np.median(semelhancas) < self.semelhanca_minima:
                return self._trocar_carro(amostras)
        self._aprender(aparencia)
        if self.status == OCUPADA and self.permanencia(t) >= self.limite_s:
            self.status = EXCEDIDA
            return Evento(self.inicio_ocupacao + self.limite_s, self.vaga, EXCEDIDA, self.limite_s)
        return None

    def _aprender(self, aparencia: np.ndarray | None):
        if aparencia is None:
            return
        if self._referencia is None:
            self._referencia = aparencia.copy()
        else:
            self._referencia = (1 - PESO_NOVA_AMOSTRA) * self._referencia + PESO_NOVA_AMOSTRA * aparencia

    def _trocar_carro(self, amostras) -> Evento:
        """Encerra a permanência do carro que saiu. O novo passa pelo filtro desde a volta."""
        evento = Evento(self._saiu_em, self.vaga, LIVRE, self._saiu_em - self.inicio_ocupacao)
        self.status = LIVRE
        self.inicio_ocupacao = None
        self._referencia = None
        for t, tem_veiculo, aparencia in amostras:
            self._janela.append((t, tem_veiculo))
            self._aprender(aparencia)
        return evento

    def _confirmar_ocupacao(self, tem_veiculo: bool, t: float) -> Evento | None:
        janela = self._janela
        if janela and t - janela[-1][0] >= self.segundos_verificar_troca:
            janela.clear()  # ficou sem quadros: o que havia antes não confirma nada
        janela.append((t, tem_veiculo))
        # mantém a menor janela que ainda cobre `segundos_para_ocupar`
        while len(janela) > 1 and t - janela[1][0] >= self.segundos_para_ocupar:
            janela.popleft()
        if t - janela[0][0] < self.segundos_para_ocupar:
            return None
        presentes = [ti for ti, veiculo in janela if veiculo]
        if not presentes or len(presentes) < self.presenca_minima * len(janela):
            return None
        janela.clear()
        self.status = OCUPADA
        self.inicio_ocupacao = presentes[0]
        return Evento(self.inicio_ocupacao, self.vaga, OCUPADA, 0.0)


class MonitorVagas:
    def __init__(self, vagas: list[Vaga], segundos_para_ocupar: float, presenca_minima: float,
                 segundos_para_liberar: float, limite_s: float,
                 semelhanca_minima: float = 0.6, segundos_verificar_troca: float = 5.0):
        self.estados = [EstadoVaga(v, segundos_para_ocupar, presenca_minima, segundos_para_liberar, limite_s,
                                   semelhanca_minima, segundos_verificar_troca)
                        for v in vagas]

    def atualizar(self, pontos_referencia: list[tuple[float, float]], t: float,
                  aparencias: list[np.ndarray | None] | None = None) -> list[Evento]:
        """Cada ponto de referência (centro da base da caixa) ocupa no máximo uma vaga.
        `aparencias` segue a ordem dos pontos. Com mais de um veículo na vaga, vale o
        mais próximo do centro dela."""
        com_veiculo = {}  # id da vaga -> (distância ao centro, aparência)
        for (x, y), aparencia in zip(pontos_referencia, aparencias or [None] * len(pontos_referencia)):
            for estado in self.estados:
                if estado.vaga.contem(x, y):
                    cx, cy = estado.vaga.centro()
                    distancia = (x - cx) ** 2 + (y - cy) ** 2
                    if estado.vaga.id not in com_veiculo or distancia < com_veiculo[estado.vaga.id][0]:
                        com_veiculo[estado.vaga.id] = (distancia, aparencia)
                    break
        eventos = []
        for estado in self.estados:
            _, aparencia = com_veiculo.get(estado.vaga.id, (None, None))
            evento = estado.atualizar(estado.vaga.id in com_veiculo, t, aparencia)
            if evento:
                eventos.append(evento)
        return eventos

    def contagem(self) -> dict[str, tuple[int, int]]:
        """Vagas livres e total, por tipo de vaga."""
        resultado = {}
        for estado in self.estados:
            livres, total = resultado.get(estado.vaga.tipo, (0, 0))
            resultado[estado.vaga.tipo] = (livres + (estado.status == LIVRE), total + 1)
        return resultado
