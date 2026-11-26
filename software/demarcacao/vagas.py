"""Vagas demarcadas por polígonos e sua leitura/gravação em JSON (RF01)."""

import json
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

TIPOS_VAGA = ("carro", "moto")


@dataclass
class Vaga:
    id: str
    tipo: str
    pontos: list[tuple[int, int]]
    _contorno: np.ndarray = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        if self.tipo not in TIPOS_VAGA:
            raise ValueError(f"Vaga {self.id}: tipo '{self.tipo}' inválido, use {TIPOS_VAGA}")
        if len(self.pontos) < 3:
            raise ValueError(f"Vaga {self.id}: o polígono precisa de pelo menos 3 pontos")
        self.pontos = [(int(x), int(y)) for x, y in self.pontos]
        self._contorno = np.array(self.pontos, dtype=np.int32)

    @property
    def contorno(self) -> np.ndarray:
        return self._contorno

    def contem(self, x: float, y: float) -> bool:
        """Verdadeiro se o ponto está dentro do polígono ou sobre a borda."""
        return cv2.pointPolygonTest(self._contorno, (float(x), float(y)), False) >= 0

    def centro(self) -> tuple[int, int]:
        x, y = self._contorno.mean(axis=0)
        return int(x), int(y)


def dividir_fileira(cantos: list[tuple[int, int]], n: int) -> list[list[tuple[int, int]]]:
    """Divide uma fileira, dada pelos 4 cantos em volta dela, em n vagas iguais no
    chão. As divisões seguem o lado do 1º ao 2º canto e respeitam a perspectiva."""
    if len(cantos) != 4:
        raise ValueError("Para dividir, marque exatamente 4 cantos")
    if n < 2:
        raise ValueError("Para dividir, use 2 vagas ou mais")
    quadrilatero = np.array(cantos, dtype=np.float32)
    if not cv2.isContourConvex(quadrilatero):
        raise ValueError("Marque os cantos em volta da fileira, sem cruzar os lados")
    retangulo = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], dtype=np.float32)
    matriz = cv2.getPerspectiveTransform(retangulo, quadrilatero)
    grade = np.array([[(i / n, lado) for i in range(n + 1)] for lado in (0, 1)], dtype=np.float32)
    frente, fundo = np.rint(cv2.perspectiveTransform(grade, matriz)).astype(int).tolist()
    return [[tuple(frente[i]), tuple(frente[i + 1]), tuple(fundo[i + 1]), tuple(fundo[i])] for i in range(n)]


def salvar_vagas(caminho: str | Path, vagas: list[Vaga], largura: int, altura: int) -> None:
    dados = {
        "resolucao": [largura, altura],
        "vagas": [{"id": v.id, "tipo": v.tipo, "pontos": [list(p) for p in v.pontos]} for v in vagas],
    }
    Path(caminho).write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")


def carregar_vagas(caminho: str | Path, largura: int | None = None, altura: int | None = None) -> list[Vaga]:
    """Lê as vagas do JSON. Se a resolução do vídeo for informada e diferente da
    resolução da demarcação, os polígonos são reescalados proporcionalmente."""
    dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    larg_orig, alt_orig = dados["resolucao"]
    ex = (largura / larg_orig) if largura else 1.0
    ey = (altura / alt_orig) if altura else 1.0
    vagas = []
    for v in dados["vagas"]:
        pontos = [(round(x * ex), round(y * ey)) for x, y in v["pontos"]]
        vagas.append(Vaga(v["id"], v["tipo"], pontos))
    ids = [v.id for v in vagas]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{caminho}: há códigos de vaga repetidos")
    return vagas
