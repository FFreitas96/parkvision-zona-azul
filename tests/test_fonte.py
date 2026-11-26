"""Testes da entrada de vídeo (RF02)."""

import time

import cv2
import numpy as np
import pytest

from software.deteccao import fonte
from software.deteccao.fonte import abrir_fonte, ler_quadros


def gravar_video(caminho, quadros=6, fps=6.0):
    saida = cv2.VideoWriter(str(caminho), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 48))
    for i in range(quadros):
        saida.write(np.full((48, 64, 3), i * 40, dtype=np.uint8))
    saida.release()


def test_arquivo_valido_comeca_do_primeiro_quadro(tmp_path):
    caminho = tmp_path / "video.mp4"
    gravar_video(caminho)
    captura, eh_arquivo = abrir_fonte(str(caminho))
    assert eh_arquivo
    _, t = next(ler_quadros(captura, eh_arquivo, taxa_fps=0))
    assert t == 0.0  # a verificação de leitura não pode consumir o primeiro quadro


def test_arquivo_que_abre_mas_nao_decodifica_gera_erro(tmp_path, monkeypatch):
    """Vídeos HDR de celular abrem no OpenCV, mas nenhum quadro é lido."""
    caminho = tmp_path / "hdr.mp4"
    caminho.write_bytes(b"x")

    class CapturaSemQuadros:
        def isOpened(self):
            return True

        def read(self):
            return False, None

        def release(self):
            pass

    monkeypatch.setattr(fonte.cv2, "VideoCapture", lambda *_: CapturaSemQuadros())
    with pytest.raises(RuntimeError, match="HDR"):
        abrir_fonte(str(caminho))


class CameraComFila:
    """Câmera ao vivo a 100 quadros/s que guarda os quadros não lidos, como um fluxo HTTP.
    Cada "quadro" é o próprio número de ordem."""

    def __init__(self, total=1000):
        self.inicio, self.n, self.total = time.monotonic(), 0, total

    def read(self):
        if self.n >= self.total:
            return False, None
        time.sleep(max(0.0, self.inicio + self.n / 100 - time.monotonic()))
        self.n += 1
        return True, self.n - 1


def test_rf02_ao_vivo_entrega_o_quadro_mais_novo_mesmo_com_processamento_lento():
    camera = CameraComFila()
    atrasos = []
    for numero, _ in ler_quadros(camera, False, taxa_fps=0):
        atrasos.append(time.monotonic() - camera.inicio - numero / 100)
        if len(atrasos) == 8:
            break
        time.sleep(0.1)  # detecção mais lenta que a câmera
    assert max(atrasos) < 0.05


def test_rf02_ao_vivo_termina_quando_a_camera_para():
    quadros = [numero for numero, _ in ler_quadros(CameraComFila(total=5), False, taxa_fps=0)]
    assert quadros and quadros[-1] == 4
