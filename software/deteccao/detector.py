"""Detecção de veículos com YOLOv8 (RF03)."""

from dataclasses import dataclass

import numpy as np


ALTURA_BASE = 1.0  # centro da base da caixa; 0.5 seria o centro da caixa


def ponto_na_caixa(x1: float, y1: float, x2: float, y2: float, altura: float = ALTURA_BASE) -> tuple[float, float]:
    """Mesmo ponto de `Deteccao.ponto_referencia`, para caixas que não são `Deteccao`."""
    return (x1 + x2) / 2, y1 + altura * (y2 - y1)


@dataclass
class Deteccao:
    x1: float
    y1: float
    x2: float
    y2: float
    classe: str
    confianca: float

    def ponto_referencia(self, altura: float = ALTURA_BASE) -> tuple[float, float]:
        """Ponto da caixa usado para decidir em que vaga o veículo está (RF04).

        `altura` é a fração da altura da caixa, contada a partir do topo: 1.0 é o
        centro da base (onde o veículo toca o chão), 0.5 é o centro da caixa."""
        return (self.x1 + self.x2) / 2, self.y1 + altura * (self.y2 - self.y1)


class Detector:
    def __init__(self, modelo: str, confianca_minima: float, classes_veiculo: dict, tamanho_entrada: int):
        from ultralytics import YOLO  # importado aqui porque carrega o PyTorch, que é lento

        self.modelo = YOLO(modelo)
        self.confianca_minima = confianca_minima
        self.classes = {int(k): v for k, v in classes_veiculo.items()}
        self.tamanho_entrada = tamanho_entrada

    def detectar(self, quadro: np.ndarray) -> list[Deteccao]:
        resultado = self.modelo.predict(
            quadro,
            conf=self.confianca_minima,
            classes=list(self.classes),
            imgsz=self.tamanho_entrada,
            verbose=False,
        )[0]
        caixas = resultado.boxes
        return [
            Deteccao(*xyxy, self.classes[int(c)], float(conf))
            for xyxy, c, conf in zip(caixas.xyxy.tolist(), caixas.cls.tolist(), caixas.conf.tolist())
        ]
