"""Entrada de vídeo: arquivo gravado, webcam ou câmera de celular por HTTP/RTSP (RF02)."""

import time
from pathlib import Path
from typing import Iterator

import cv2
import numpy as np

DICA_LEITURA = ("Vídeos gravados com HDR no celular costumam abrir sem decodificar: grave com o "
                "HDR desligado, em 1080p, ou converta o vídeo para um formato padrão.")


def abrir_fonte(fonte: str) -> tuple[cv2.VideoCapture, bool]:
    """`fonte` pode ser um caminho de vídeo, o índice da webcam ("0") ou uma URL
    (ex.: http://192.168.0.10:8080/video do app IP Webcam). Retorna a captura e
    se a fonte é um arquivo gravado."""
    eh_arquivo = Path(fonte).is_file()
    captura = cv2.VideoCapture(int(fonte) if fonte.isdigit() else fonte)
    if not captura.isOpened():
        raise RuntimeError(f"Não foi possível abrir a fonte de vídeo: {fonte}")
    if eh_arquivo:
        # sem esta verificação, um arquivo que abre mas não decodifica encerra a sessão sem nenhum quadro
        if not captura.read()[0]:
            captura.release()
            raise RuntimeError(f"O vídeo abriu, mas nenhum quadro pôde ser lido: {fonte}. {DICA_LEITURA}")
        captura.set(cv2.CAP_PROP_POS_FRAMES, 0)
    return captura, eh_arquivo


def ler_quadros(captura: cv2.VideoCapture, eh_arquivo: bool, taxa_fps: float) -> Iterator[tuple[np.ndarray, float]]:
    """Gera (quadro, t) na taxa configurada (0 = todos os quadros).

    Em arquivo, t vem da posição no vídeo, então os tempos ficam corretos mesmo
    que o processamento seja mais rápido ou mais lento que o tempo real. Ao
    vivo, t é o relógio desde o início da sessão."""
    if eh_arquivo:
        fps_video = captura.get(cv2.CAP_PROP_FPS) or 30.0
        passo = max(1, round(fps_video / taxa_fps)) if taxa_fps else 1
        indice = 0
        while True:
            ok, quadro = captura.read()
            if not ok:
                return
            yield quadro, indice / fps_video
            for _ in range(passo - 1):
                if not captura.grab():
                    return
            indice += passo
    else:
        intervalo = 1 / taxa_fps if taxa_fps else 0.0
        inicio = time.monotonic()
        ultimo = -intervalo
        while True:
            ok, quadro = captura.read()
            if not ok:
                return
            t = time.monotonic() - inicio
            if t - ultimo >= intervalo:
                ultimo = t
                yield quadro, t
