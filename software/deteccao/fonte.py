"""Entrada de vídeo: arquivo gravado, webcam ou câmera de celular por HTTP/RTSP (RF02)."""

import threading
import time
from pathlib import Path
from typing import Iterator

import cv2
import numpy as np

DICA_LEITURA = ("Vídeos gravados com HDR no celular costumam abrir sem decodificar: grave com o "
                "HDR desligado, em 1080p, ou converta o vídeo para um formato padrão.")
ESPERA_RECONEXAO_S = 2.0  # intervalo entre as tentativas de reabrir a câmera
AVISO_SEM_QUADRO_S = 1.0  # sem quadro novo por esse tempo, quem chama recebe (None, t)


def _alvo(fonte: str) -> int | str:
    return int(fonte) if fonte.isdigit() else fonte


def abrir_fonte(fonte: str) -> tuple[cv2.VideoCapture, bool]:
    """`fonte` pode ser um caminho de vídeo, o índice da webcam ("0") ou uma URL
    (ex.: http://192.168.0.10:8080/video do app IP Webcam). Retorna a captura e
    se a fonte é um arquivo gravado."""
    eh_arquivo = Path(fonte).is_file()
    captura = cv2.VideoCapture(_alvo(fonte))
    if not captura.isOpened():
        raise RuntimeError(f"Não foi possível abrir a fonte de vídeo: {fonte}")
    if eh_arquivo:
        # sem esta verificação, um arquivo que abre mas não decodifica encerra a sessão sem nenhum quadro
        if not captura.read()[0]:
            captura.release()
            raise RuntimeError(f"O vídeo abriu, mas nenhum quadro pôde ser lido: {fonte}. {DICA_LEITURA}")
        captura.set(cv2.CAP_PROP_POS_FRAMES, 0)
    return captura, eh_arquivo


def ler_quadros(captura: cv2.VideoCapture, eh_arquivo: bool, taxa_fps: float,
                fonte: str | None = None) -> Iterator[tuple[np.ndarray | None, float]]:
    """Gera (quadro, t) na taxa configurada (0 = todos os quadros).

    Em arquivo, t vem da posição no vídeo, então os tempos ficam corretos mesmo
    que o processamento seja mais rápido ou mais lento que o tempo real. Ao
    vivo, t é o relógio desde o início da sessão.

    Ao vivo, informando `fonte`, a câmera que cai é reaberta até voltar. Enquanto
    não há quadro novo, é gerado (None, t), para quem chama continuar respondendo."""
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
        yield from _ler_ao_vivo(captura, 1 / taxa_fps if taxa_fps else 0.0, fonte)


def _ler_ao_vivo(captura: cv2.VideoCapture, intervalo: float,
                 fonte: str | None) -> Iterator[tuple[np.ndarray | None, float]]:
    """Lê a câmera sem parar numa thread e entrega só o quadro mais novo. Sem isso,
    quando a detecção é mais lenta que a câmera, os quadros se acumulam na fila e o
    atraso cresce durante a sessão inteira."""
    novidade = threading.Condition()
    parar = threading.Event()
    mais_novo, terminou = None, False

    def ler():
        nonlocal mais_novo, terminou
        sem_sinal = False
        while not parar.is_set():
            ok, quadro = captura.read()
            if ok:
                if sem_sinal:
                    print("Sinal da câmera recuperado.")
                    sem_sinal = False
                with novidade:
                    mais_novo = quadro
                    novidade.notify()
            elif fonte is None:
                with novidade:
                    terminou = True
                    novidade.notify()
                return
            else:
                if not sem_sinal:
                    print("Sem sinal da câmera, reconectando... (q ou Ctrl+C encerra)")
                    sem_sinal = True
                captura.release()
                while not parar.wait(ESPERA_RECONEXAO_S) and not captura.open(_alvo(fonte)):
                    pass

    leitor = threading.Thread(target=ler, daemon=True)
    leitor.start()
    inicio = time.monotonic()
    ultimo = -intervalo
    try:
        while True:
            time.sleep(max(0.0, ultimo + intervalo - (time.monotonic() - inicio)))
            limite = time.monotonic() + AVISO_SEM_QUADRO_S
            with novidade:
                # espera em fatias, para o Ctrl+C funcionar no Windows
                while mais_novo is None and not terminou and time.monotonic() < limite:
                    novidade.wait(min(0.5, AVISO_SEM_QUADRO_S))
                quadro, mais_novo = mais_novo, None
            if quadro is None and terminou:
                return
            t = time.monotonic() - inicio
            if quadro is not None:
                ultimo = t
            yield quadro, t
    finally:
        parar.set()
        # a captura só pode ser liberada depois que a leitura parar. Abrir ou ler uma
        # câmera de rede fora do ar pode demorar cerca de 30 s para desistir
        leitor.join(timeout=35)
