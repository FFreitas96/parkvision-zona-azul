"""Aparência do veículo, para perceber quando outro carro assumiu a vaga (RF07).

É uma miniatura em tons de cinza do miolo da caixa, mantida só na memória. Não
serve para identificar placas nem pessoas (RNF06), apenas para comparar o que
estava na vaga antes e depois de uma ausência.
"""

import cv2
import numpy as np

LADO = 24


def assinatura(quadro: np.ndarray, x1: float, y1: float, x2: float, y2: float) -> np.ndarray | None:
    """Miniatura do miolo da caixa (sem 1/8 de cada borda), com média zero."""
    mx, my = (x2 - x1) / 8, (y2 - y1) / 8
    recorte = quadro[max(0, int(y1 + my)):max(0, int(y2 - my)), max(0, int(x1 + mx)):max(0, int(x2 - mx))]
    if recorte.size == 0:
        return None
    miniatura = cv2.resize(cv2.cvtColor(recorte, cv2.COLOR_BGR2GRAY), (LADO, LADO), interpolation=cv2.INTER_AREA)
    vetor = miniatura.astype(np.float32).ravel()
    return vetor - vetor.mean()


def semelhanca(a: np.ndarray, b: np.ndarray) -> float:
    """Correlação entre duas assinaturas: 1 é igual, perto de 0 não tem relação.
    Não muda se a imagem inteira clarear, escurecer ou perder contraste."""
    norma = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(a @ b) / norma if norma else 1.0  # sem textura não há como afirmar que mudou
