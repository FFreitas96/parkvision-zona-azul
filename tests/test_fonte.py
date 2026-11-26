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


class CameraQueCai:
    """Entrega 3 quadros, perde o sinal e volta a entregar depois de reaberta."""

    def __init__(self, tentativas_falhas=2):
        self.quadros, self.n, self.falhas = [1, 2, 3], 0, tentativas_falhas

    def read(self):
        time.sleep(0.01)
        if not self.quadros:
            return False, None
        return True, self.quadros.pop(0)

    def release(self):
        pass

    def open(self, alvo):
        assert alvo == 0  # a webcam "0" é reaberta pelo índice
        if self.falhas:
            self.falhas -= 1
            return False
        self.quadros = [4, 5, 6]
        return True


def test_rf02_reconecta_quando_a_camera_cai(monkeypatch):
    monkeypatch.setattr(fonte, "ESPERA_RECONEXAO_S", 0.01)
    lidos = []
    for numero, _ in ler_quadros(CameraQueCai(), False, taxa_fps=0, fonte="0"):
        lidos.append(numero)
        if numero == 6:
            break
    assert lidos[-1] == 6


def test_rf02_sem_quadro_avisa_quem_chama_para_a_janela_nao_travar(monkeypatch):
    monkeypatch.setattr(fonte, "ESPERA_RECONEXAO_S", 0.01)
    monkeypatch.setattr(fonte, "AVISO_SEM_QUADRO_S", 0.05)
    quadros = ler_quadros(CameraQueCai(tentativas_falhas=10**6), False, taxa_fps=0, fonte="0")
    recebidos = [next(quadros)[0] for _ in range(6)]
    quadros.close()
    assert recebidos[-1] is None
