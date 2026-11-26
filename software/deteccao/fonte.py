"""Entrada de vídeo: arquivo gravado, webcam ou câmera de celular por HTTP/RTSP (RF02)."""

import threading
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
        yield from _ler_ao_vivo(captura, 1 / taxa_fps if taxa_fps else 0.0)


def _ler_ao_vivo(captura: cv2.VideoCapture, intervalo: float) -> Iterator[tuple[np.ndarray, float]]:
    """Lê a câmera sem parar numa thread e entrega só o quadro mais novo. Sem isso,
    quando a detecção é mais lenta que a câmera, os quadros se acumulam na fila e o
    atraso cresce durante a sessão inteira."""
    novidade = threading.Condition()
    parar = threading.Event()
    mais_novo, terminou = None, False

    def ler():
        nonlocal mais_novo, terminou
        ok = True
        while ok and not parar.is_set():
            ok, quadro = captura.read()
            with novidade:
                if ok:
                    mais_novo = quadro
                else:
                    terminou = True
                novidade.notify()

    leitor = threading.Thread(target=ler, daemon=True)
    leitor.start()
    inicio = time.monotonic()
    ultimo = -intervalo
    try:
        while True:
            time.sleep(max(0.0, ultimo + intervalo - (time.monotonic() - inicio)))
            with novidade:
                # espera em fatias, para o Ctrl+C funcionar no Windows
                while mais_novo is None and not terminou:
                    novidade.wait(0.5)
                quadro, mais_novo = mais_novo, None
            if quadro is None:
                return
            ultimo = time.monotonic() - inicio
            yield quadro, ultimo
    finally:
        parar.set()
        leitor.join(timeout=5)  # a captura só pode ser liberada depois que a leitura parar
