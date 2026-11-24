"""Registro de eventos em CSV (RF08).

Cada sessão começa com uma linha `inicio_sessao` por vaga (todas livres) e
termina com uma linha `fim_sessao` por vaga, com o status e a permanência
naquele instante. Entre elas, uma linha `mudanca` a cada mudança de estado.
"""

import csv
from datetime import datetime, timedelta
from pathlib import Path

from software.deteccao.estado import Evento, MonitorVagas

CAMPOS = ["data_hora", "t_video_s", "evento", "vaga", "tipo", "status", "permanencia_s"]


class RegistroCSV:
    def __init__(self, caminho: str | Path, inicio: datetime):
        self.caminho = Path(caminho)
        self.inicio = inicio
        self._arquivo = open(self.caminho, "w", newline="", encoding="utf-8")
        self._escritor = csv.writer(self._arquivo)
        self._escritor.writerow(CAMPOS)

    def _linha(self, t: float, evento: str, vaga_id: str, tipo: str, status: str, permanencia_s: float):
        data_hora = (self.inicio + timedelta(seconds=t)).isoformat(sep=" ", timespec="seconds")
        self._escritor.writerow([data_hora, f"{t:.2f}", evento, vaga_id, tipo, status, f"{permanencia_s:.1f}"])
        self._arquivo.flush()  # não perder eventos se a sessão for interrompida

    def inicio_sessao(self, monitor: MonitorVagas, t: float = 0.0):
        for e in monitor.estados:
            self._linha(t, "inicio_sessao", e.vaga.id, e.vaga.tipo, e.status, 0.0)

    def mudanca(self, ev: Evento):
        self._linha(ev.t, "mudanca", ev.vaga.id, ev.vaga.tipo, ev.status, ev.permanencia_s)

    def fim_sessao(self, monitor: MonitorVagas, t: float):
        for e in monitor.estados:
            self._linha(t, "fim_sessao", e.vaga.id, e.vaga.tipo, e.status, e.permanencia(t))

    def fechar(self):
        self._arquivo.close()
