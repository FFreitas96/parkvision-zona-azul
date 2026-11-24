"""Detecção de veículos com YOLOv8 (RF03)."""

from dataclasses import dataclass

import numpy as np


@dataclass
class Deteccao:
    x1: float
    y1: float
    x2: float
    y2: float
    classe: str
    confianca: float

    @property
    def ponto_referencia(self) -> tuple[float, float]:
        """Centro da base da caixa: onde o veículo toca o chão (RF04)."""
        return (self.x1 + self.x2) / 2, self.y2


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
