"""Regras de ocupação por vaga: filtro temporal e cronômetro de permanência (RF04, RF07).

Uma vaga livre fica ocupada quando há veículo em pelo menos `presenca_minima`
dos quadros processados nos últimos `segundos_para_ocupar` segundos. A janela
longa descarta veículos parados no trânsito, e a fração tolera as falhas curtas
de detecção de um carro estacionado.

Os tempos `t` são segundos de vídeo desde o início da sessão. Os eventos são
datados no momento efetivo da mudança (primeiro quadro com veículo na janela
que confirmou a ocupação, ou instante em que a vaga ficou vazia), e não no
momento em que o filtro confirmou. Assim a permanência gravada é a real.
"""

from collections import deque
from dataclasses import dataclass

from software.demarcacao.vagas import Vaga

LIVRE = "livre"
OCUPADA = "ocupada"
EXCEDIDA = "excedida"  # ocupada há mais que o limite regulamentar


@dataclass
class Evento:
    t: float
    vaga: Vaga
    status: str
    permanencia_s: float


class EstadoVaga:
    def __init__(self, vaga: Vaga, segundos_para_ocupar: float, presenca_minima: float,
                 segundos_para_liberar: float, limite_s: float):
        self.vaga = vaga
        self.segundos_para_ocupar = segundos_para_ocupar
        self.presenca_minima = presenca_minima
        self.segundos_para_liberar = segundos_para_liberar
        self.limite_s = limite_s
        self.status = LIVRE
        self.inicio_ocupacao: float | None = None
        self._janela: deque[tuple[float, bool]] = deque()
        self._vazia_desde: float | None = None

    def permanencia(self, t: float) -> float:
        return 0.0 if self.inicio_ocupacao is None else t - self.inicio_ocupacao

    def atualizar(self, tem_veiculo: bool, t: float) -> Evento | None:
        if self.status == LIVRE:
            return self._confirmar_ocupacao(tem_veiculo, t)

        if not tem_veiculo:
            if self._vazia_desde is None:
                self._vazia_desde = t
            if t - self._vazia_desde >= self.segundos_para_liberar:
                fim = self._vazia_desde
                permanencia = fim - self.inicio_ocupacao
                self.status = LIVRE
                self.inicio_ocupacao = None
                self._vazia_desde = None
                return Evento(fim, self.vaga, LIVRE, permanencia)
            return None

        self._vazia_desde = None
        if self.status == OCUPADA and self.permanencia(t) >= self.limite_s:
            self.status = EXCEDIDA
            return Evento(self.inicio_ocupacao + self.limite_s, self.vaga, EXCEDIDA, self.limite_s)
        return None

    def _confirmar_ocupacao(self, tem_veiculo: bool, t: float) -> Evento | None:
        janela = self._janela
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
                 segundos_para_liberar: float, limite_s: float):
        self.estados = [EstadoVaga(v, segundos_para_ocupar, presenca_minima, segundos_para_liberar, limite_s)
                        for v in vagas]

    def atualizar(self, pontos_referencia: list[tuple[float, float]], t: float) -> list[Evento]:
        """Cada ponto de referência (centro da base da caixa) ocupa no máximo uma vaga."""
        com_veiculo = set()
        for x, y in pontos_referencia:
            for estado in self.estados:
                if estado.vaga.contem(x, y):
                    com_veiculo.add(estado.vaga.id)
                    break
        eventos = []
        for estado in self.estados:
            evento = estado.atualizar(estado.vaga.id in com_veiculo, t)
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
