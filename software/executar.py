"""Programa principal: detecta os veículos, decide o estado das vagas, mostra o
painel e grava os eventos em CSV.

Uso: python -m software.executar --fonte video.mp4 [--inicio "2026-11-03 09:00:00"] [--sem-janela]

Teclas no painel: p pausa, q ou Esc encerra a sessão.
"""

import argparse
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import cv2
import pandas as pd

from software.demarcacao.vagas import carregar_vagas
from software.deteccao.aparencia import assinatura
from software.deteccao.detector import ALTURA_BASE, Detector
from software.deteccao.estado import MonitorVagas
from software.deteccao.fonte import abrir_fonte, ler_quadros
from software.metricas.registro import RegistroCSV
from software.metricas.resumo import gerar_resumo, imprimir_resumo
from software.painel import painel

JANELA = "ParkVision ZA - painel do operador"


def main():
    parser = argparse.ArgumentParser(description="Monitora as vagas da Zona Azul em um vídeo ou câmera.")
    parser.add_argument("--fonte", required=True, help="vídeo, índice da webcam (ex.: 0) ou URL do celular")
    parser.add_argument("--vagas", type=Path, default=Path("config/vagas.json"))
    parser.add_argument("--parametros", type=Path, default=Path("config/parametros.json"))
    parser.add_argument("--inicio", type=datetime.fromisoformat,
                        help="data e hora do início da gravação, para datar os eventos de um vídeo gravado")
    parser.add_argument("--sem-janela", action="store_true", help="processa sem exibir o painel (mais rápido)")
    args = parser.parse_args()

    p = json.loads(args.parametros.read_text(encoding="utf-8"))
    captura, eh_arquivo = abrir_fonte(args.fonte)
    largura = int(captura.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura = int(captura.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duracao_video = captura.get(cv2.CAP_PROP_FRAME_COUNT) / (captura.get(cv2.CAP_PROP_FPS) or 30) if eh_arquivo else 0

    monitor = MonitorVagas(
        carregar_vagas(args.vagas, largura, altura),
        segundos_para_ocupar=p["segundos_para_ocupar"],
        presenca_minima=p["presenca_minima"],
        segundos_para_liberar=p["segundos_para_liberar"],
        limite_s=p["limite_permanencia_min"] * 60,
        semelhanca_minima=p["semelhanca_mesmo_carro"],
        segundos_verificar_troca=p["segundos_verificar_troca"],
    )
    print("Carregando o modelo...")
    detector = Detector(p["modelo"], p["confianca_minima"], p["classes_veiculo"], p["tamanho_entrada"])

    altura_ponto = p.get("altura_ponto_referencia", ALTURA_BASE)
    inicio = args.inicio or datetime.now()
    pasta = Path(p["pasta_eventos"])
    pasta.mkdir(parents=True, exist_ok=True)
    caminho_eventos = pasta / f"eventos_{inicio:%Y%m%d_%H%M%S}.csv"
    registro = RegistroCSV(caminho_eventos, inicio)
    registro.inicio_sessao(monitor)
    print(f"Sessão iniciada. Eventos em {caminho_eventos}")

    t = 0.0
    fps = 0.0
    quadros_processados = 0
    relogio_inicio = time.perf_counter()
    ultimo_progresso = 0.0
    try:
        for quadro, t in ler_quadros(captura, eh_arquivo, p["taxa_processamento_fps"], args.fonte):
            if quadro is None:  # câmera sem sinal: só mantém a janela respondendo
                if not args.sem_janela and cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
                continue
            antes = time.perf_counter()
            deteccoes = detector.detectar(quadro)
            pontos = [d.ponto_referencia(altura_ponto) for d in deteccoes]
            # calculadas antes do painel, que desenha sobre o quadro
            aparencias = [assinatura(quadro, d.x1, d.y1, d.x2, d.y2) for d in deteccoes]
            for evento in monitor.atualizar(pontos, t, aparencias):
                registro.mudanca(evento)
                print(f"[{inicio + timedelta(seconds=evento.t):%H:%M:%S}] vaga {evento.vaga.id}: {evento.status}")
            quadros_processados += 1

            if args.sem_janela:
                fps = quadros_processados / (time.perf_counter() - relogio_inicio)
                if eh_arquivo and t - ultimo_progresso >= 300:
                    ultimo_progresso = t
                    print(f"Processado {painel.formatar_duracao(t)} de {painel.formatar_duracao(duracao_video)} "
                          f"({fps:.1f} FPS)")
                continue

            painel.desenhar(quadro, monitor, t, fps, pontos)
            if quadro.shape[1] > p["largura_exibicao"]:
                fator = p["largura_exibicao"] / quadro.shape[1]
                quadro = cv2.resize(quadro, None, fx=fator, fy=fator, interpolation=cv2.INTER_AREA)
            cv2.imshow(JANELA, quadro)
            # FPS do processamento (detecção + regras + painel), média móvel
            instantaneo = 1 / max(time.perf_counter() - antes, 1e-6)
            fps = instantaneo if fps == 0 else 0.9 * fps + 0.1 * instantaneo

            tecla = cv2.waitKey(1) & 0xFF
            if tecla == ord("p"):
                tecla = cv2.waitKey(0) & 0xFF
            if tecla in (ord("q"), 27) or cv2.getWindowProperty(JANELA, cv2.WND_PROP_VISIBLE) < 1:
                break
    except KeyboardInterrupt:
        print("Interrompido pelo usuário.")
    finally:
        registro.fim_sessao(monitor, t)
        registro.fechar()
        captura.release()
        cv2.destroyAllWindows()

    tempo_total = time.perf_counter() - relogio_inicio
    print(f"\nQuadros processados: {quadros_processados}, média de "
          f"{quadros_processados / max(tempo_total, 1e-6):.1f} FPS")
    resumo = gerar_resumo(pd.read_csv(caminho_eventos))
    caminho_resumo = pasta / caminho_eventos.name.replace("eventos_", "resumo_")
    resumo.to_csv(caminho_resumo, index=False)
    print(f"\nResumo da sessão ({caminho_resumo}):")
    imprimir_resumo(resumo)


if __name__ == "__main__":
    main()
