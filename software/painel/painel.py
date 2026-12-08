"""Painel do operador desenhado sobre o vídeo (RF05, RF06).

Topo: vagas livres por tipo. Vagas: contorno verde (livre), vermelho (ocupada)
ou amarelo (acima do limite), com o cronômetro. Rodapé: alertas de permanência.
"""

import cv2
import numpy as np

from software.deteccao.estado import EXCEDIDA, LIVRE, OCUPADA, MonitorVagas
from software.painel.texto import escrever

CORES = {LIVRE: (0, 200, 0), OCUPADA: (0, 0, 230), EXCEDIDA: (0, 220, 255)}  # BGR
BRANCO, PRETO, CINZA = (255, 255, 255), (0, 0, 0), (40, 40, 40)
ROTULO_TIPO = {"carro": "carros", "moto": "motos"}


def formatar_duracao(segundos: float) -> str:
    horas, minutos = divmod(int(segundos) // 60, 60)
    return f"{horas}h{minutos:02d}"


def texto_contagem(monitor: MonitorVagas) -> str:
    contagem = monitor.contagem()
    livres = sum(l for l, _ in contagem.values())
    total = sum(t for _, t in contagem.values())
    por_tipo = " · ".join(f"{ROTULO_TIPO[tipo]} {l}/{t}" for tipo, (l, t) in sorted(contagem.items()))
    return f"Vagas livres: {livres} / {total}   ({por_tipo})"


def desenhar(quadro: np.ndarray, monitor: MonitorVagas, t: float, fps: float,
             pontos_referencia: list[tuple[float, float]]) -> None:
    altura, largura = quadro.shape[:2]
    escala = largura / 1280
    tam = max(12, int(22 * escala))
    espessura = max(2, int(3 * escala))

    camada = quadro.copy()
    for e in monitor.estados:
        cv2.fillPoly(camada, [e.vaga.contorno], CORES[e.status])
    cv2.addWeighted(camada, 0.25, quadro, 0.75, 0, quadro)
    for e in monitor.estados:
        cv2.polylines(quadro, [e.vaga.contorno], True, CORES[e.status], espessura)
    for x, y in pontos_referencia:
        cv2.circle(quadro, (int(x), int(y)), max(3, int(4 * escala)), BRANCO, -1)

    faixa = int(tam * 2)
    cv2.rectangle(quadro, (0, 0), (largura, faixa), CINZA, -1)
    textos = [
        (texto_contagem(monitor), (int(10 * escala), int(tam * 0.45)), tam, BRANCO, None),
        (f"{fps:.1f} FPS", (largura - int(tam * 5), int(tam * 0.45)), int(tam * 0.8), BRANCO, None),
    ]
    for e in monitor.estados:
        rotulo = e.vaga.id if e.status == LIVRE else f"{e.vaga.id} {formatar_duracao(e.permanencia(t))}"
        cx, cy = e.vaga.centro()
        textos.append((rotulo, (cx - tam, cy - tam // 2), int(tam * 0.8), PRETO, CORES[e.status]))

    excedidas = [e for e in monitor.estados if e.status == EXCEDIDA]
    if excedidas:
        # texto curto para caber na largura mesmo com várias vagas excedidas
        alertas = "Acima do limite: " + " · ".join(
            f"{e.vaga.id} {formatar_duracao(e.permanencia(t))}" for e in excedidas)
        cv2.rectangle(quadro, (0, altura - faixa), (largura, altura), CINZA, -1)
        textos.append((alertas, (int(10 * escala), altura - faixa + int(tam * 0.45)), tam, CORES[EXCEDIDA], None))
    escrever(quadro, textos)
