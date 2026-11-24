"""Escrita de texto com acentos sobre quadros OpenCV.

O cv2.putText não desenha acentos, então o texto é desenhado com o Pillow,
em uma única conversão por quadro."""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTES = ("arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf")


@lru_cache(maxsize=32)
def fonte(tamanho: int) -> ImageFont.FreeTypeFont:
    for nome in FONTES:
        try:
            return ImageFont.truetype(nome, tamanho)
        except OSError:
            pass
    return ImageFont.load_default(size=tamanho)


def escrever(quadro: np.ndarray, textos: list[tuple[str, tuple[int, int], int, tuple, tuple | None]]) -> None:
    """Desenha no próprio quadro uma lista de (texto, (x, y), tamanho, cor_bgr, fundo_bgr ou None)."""
    if not textos:
        return
    imagem = Image.fromarray(quadro[:, :, ::-1])
    desenho = ImageDraw.Draw(imagem)
    for texto, (x, y), tamanho, cor, fundo in textos:
        f = fonte(tamanho)
        if fundo is not None:
            x0, y0, x1, y1 = desenho.textbbox((x, y), texto, font=f)
            desenho.rectangle((x0 - 4, y0 - 3, x1 + 4, y1 + 3), fill=tuple(reversed(fundo)))
        desenho.text((x, y), texto, font=f, fill=tuple(reversed(cor)))
    quadro[:] = np.asarray(imagem)[:, :, ::-1]
