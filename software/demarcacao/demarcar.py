"""Ferramenta de demarcação das vagas sobre um quadro da câmera (RF01).

Uso: python -m software.demarcacao.demarcar --fonte video.mp4 [--segundo 10] [--saida config/vagas.json]

Os pontos amarelos são os pontos de referência (centro da base da caixa) dos
veículos que o YOLO detecta no quadro. Para a vaga ser ocupada, o polígono
precisa cobrir o ponto amarelo do veículo estacionado nela.

Controles:
  clique esquerdo        adiciona um ponto ao polígono atual
  clique direito, Enter  fecha a vaga (mínimo de 3 pontos)
  t                      alterna o tipo da próxima vaga (carro ou moto)
  número e d             divide a fileira em N vagas: marque os 4 cantos em volta
                         dela (os 2 primeiros no lado onde as vagas se repetem),
                         digite N e aperte d
  z                     desfaz o último ponto; sem pontos, apaga a última vaga
  s                      salva o JSON
  q, Esc                 sai (com alterações não salvas, pede para apertar de novo)
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from software.demarcacao.vagas import TIPOS_VAGA, Vaga, carregar_vagas, dividir_fileira, salvar_vagas
from software.deteccao.detector import ALTURA_BASE, Detector
from software.deteccao.fonte import DICA_LEITURA
from software.painel.painel import CORES
from software.painel.texto import escrever

JANELA = "ParkVision ZA - demarcacao das vagas"  # sem acentos: no Windows o OpenCV perde o mouse em títulos com acento
LARGURA_MAX = 1280
COR_TIPO = {"carro": CORES["livre"], "moto": (255, 160, 0)}
AMARELO, PRETO = (0, 255, 255), (0, 0, 0)


def capturar_quadro(fonte: str, segundo: float) -> np.ndarray:
    captura = cv2.VideoCapture(int(fonte) if fonte.isdigit() else fonte)
    if not captura.isOpened():
        raise RuntimeError(f"Não foi possível abrir a fonte de vídeo: {fonte}")
    if Path(fonte).is_file():
        captura.set(cv2.CAP_PROP_POS_MSEC, segundo * 1000)
        ok, quadro = captura.read()
    else:
        for _ in range(15):  # descarta os primeiros quadros, que costumam vir escuros
            ok, quadro = captura.read()
    captura.release()
    if not ok:
        raise RuntimeError(f"Não foi possível ler um quadro da fonte. {DICA_LEITURA}")
    return quadro


def proximo_id(vagas: list[Vaga]) -> str:
    usados = {v.id for v in vagas}
    n = 1
    while f"V{n:02d}" in usados:
        n += 1
    return f"V{n:02d}"


def main():
    parser = argparse.ArgumentParser(description="Demarca as vagas sobre um quadro do vídeo.")
    parser.add_argument("--fonte", required=True, help="vídeo, índice da webcam ou URL do celular")
    parser.add_argument("--segundo", type=float, default=0, help="instante do vídeo usado como fundo")
    parser.add_argument("--saida", type=Path, default=Path("config/vagas.json"))
    parser.add_argument("--parametros", type=Path, default=Path("config/parametros.json"))
    args = parser.parse_args()

    quadro = capturar_quadro(args.fonte, args.segundo)
    print("Detectando veículos no quadro...")
    p = json.loads(args.parametros.read_text(encoding="utf-8"))
    detector = Detector(p["modelo"], p["confianca_minima"], p["classes_veiculo"], p["tamanho_entrada"])
    referencias = [(int(x), int(y)) for x, y in (d.ponto_referencia(p.get("altura_ponto_referencia", ALTURA_BASE))
                                                for d in detector.detectar(quadro))]
    altura, largura = quadro.shape[:2]
    escala = min(1.0, LARGURA_MAX / largura)
    vagas = carregar_vagas(args.saida, largura, altura) if args.saida.exists() else []
    pontos: list[tuple[int, int]] = []
    tipo = TIPOS_VAGA[0]
    alterado = False
    numero = ""  # dígitos de N para dividir uma fileira
    mensagem = (f"{len(vagas)} vagas carregadas de {args.saida}" if vagas else "Clique para marcar os cantos da vaga")
    mensagem += f" | {len(referencias)} veículos: o polígono deve cobrir o ponto amarelo"

    def fechar_vaga():
        nonlocal pontos, mensagem, alterado
        if len(pontos) < 3:
            mensagem = "A vaga precisa de pelo menos 3 pontos"
            return
        vaga = Vaga(proximo_id(vagas), tipo, pontos)
        vagas.append(vaga)
        pontos = []
        alterado = True
        mensagem = f"Vaga {vaga.id} ({vaga.tipo}) criada"

    def dividir(n):
        nonlocal pontos, mensagem, alterado
        try:
            partes = dividir_fileira(pontos, n)
        except ValueError as erro:
            mensagem = str(erro)
            return
        for parte in partes:
            vagas.append(Vaga(proximo_id(vagas), tipo, parte))
        pontos = []
        alterado = True
        mensagem = f"{n} vagas ({tipo}) criadas"

    def ao_clicar(evento, x, y, _flags, _param):
        if evento == cv2.EVENT_LBUTTONDOWN:
            pontos.append((int(x / escala), int(y / escala)))
        elif evento == cv2.EVENT_RBUTTONDOWN:
            fechar_vaga()

    cv2.namedWindow(JANELA)
    cv2.setMouseCallback(JANELA, ao_clicar)
    while True:
        tela = quadro.copy()
        tam = max(14, int(20 * largura / 1280))
        textos = []
        for v in vagas:
            cv2.polylines(tela, [v.contorno], True, COR_TIPO[v.tipo], 2)
            cx, cy = v.centro()
            textos.append((f"{v.id} {v.tipo}", (cx - tam, cy), tam, (0, 0, 0), COR_TIPO[v.tipo]))
        for r in referencias:
            cv2.circle(tela, r, 8, PRETO, -1)
            cv2.circle(tela, r, 6, AMARELO, -1)
        if pontos:
            cv2.polylines(tela, [np.array(pontos, np.int32)], False, (255, 255, 255), 2)
            for p in pontos:
                cv2.circle(tela, p, 4, (255, 255, 255), -1)
        textos.append((f"Tipo da próxima vaga: {tipo} (t alterna) | Enter/botão direito fecha | "
                       f"N+d divide | z desfaz | s salva | q sai", (10, 10), tam, (255, 255, 255), (40, 40, 40)))
        textos.append((mensagem, (10, 20 + tam * 2), tam, (255, 255, 255), (40, 40, 40)))
        escrever(tela, textos)
        if escala < 1:
            tela = cv2.resize(tela, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
        cv2.imshow(JANELA, tela)

        tecla = cv2.waitKey(30) & 0xFF
        if tecla in (ord("q"), 27):
            if not alterado or mensagem.startswith("Alterações não salvas"):
                break
            mensagem = "Alterações não salvas: s salva, q de novo sai sem salvar"
            continue
        if ord("0") <= tecla <= ord("9"):
            numero += chr(tecla)
            mensagem = f"Dividir em {numero} vagas: aperte d"
        elif tecla == ord("d"):
            dividir(int(numero or 0))
            numero = ""
        elif tecla != 255:  # 255 = nenhuma tecla; qualquer outra descarta o número digitado
            numero = ""
        if tecla == 13:
            fechar_vaga()
        elif tecla == ord("t"):
            tipo = TIPOS_VAGA[(TIPOS_VAGA.index(tipo) + 1) % len(TIPOS_VAGA)]
        elif tecla == ord("z"):
            if pontos:
                pontos.pop()
            elif vagas:
                mensagem = f"Vaga {vagas.pop().id} apagada"
                alterado = True
        elif tecla == ord("s"):
            args.saida.parent.mkdir(parents=True, exist_ok=True)
            salvar_vagas(args.saida, vagas, largura, altura)
            mensagem = f"{len(vagas)} vagas salvas em {args.saida}"
            alterado = False
        if cv2.getWindowProperty(JANELA, cv2.WND_PROP_VISIBLE) < 1:
            if alterado:
                print("Janela fechada com alterações não salvas: as vagas novas ou apagadas foram perdidas.")
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
