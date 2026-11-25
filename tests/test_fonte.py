"""Testes da entrada de vídeo (RF02)."""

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
