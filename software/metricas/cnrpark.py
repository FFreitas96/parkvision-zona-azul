"""Acerto por vaga no dataset público CNRPark-EXT (9 câmeras, sol, nublado e chuva).

Cada foto do dataset tem a marcação oficial (livre ou ocupada) de cada vaga.
O script roda o YOLO em cada foto, decide o estado de cada vaga com a mesma
regra do sistema e compara com a marcação, por câmera e por clima.

As vagas do dataset são quadrados sobre o corpo do carro, e não polígonos no
chão como os da nossa demarcação. Por isso são medidos três pontos de
referência: a base da caixa (regra do sistema), 75% da altura e o centro da caixa.
O centro favorece o CNRPark por causa dessa geometria; na Zona Azul, com polígonos
no chão, o ponto deve ser escolhido nos vídeos do próprio trecho.

Dataset (licença ODbL 1.0): http://cnrpark.it
Uso: python -m software.metricas.cnrpark videos/cnrpark --tamanhos 640 1280 --confiancas 0.35 0.2
"""

import argparse
import json
from pathlib import Path

import cv2
import pandas as pd

from software.demarcacao.vagas import Vaga
from software.deteccao.detector import ponto_na_caixa
from software.deteccao.estado import LIVRE, MonitorVagas
from software.metricas.validacao import calcular_metricas

ESCALA = 1000 / 2592  # coordenadas das vagas estão na resolução original
CLIMAS = {"S": "sol", "O": "nublado", "R": "chuva"}
PASTA_CLIMA = {"S": "SUNNY", "O": "OVERCAST", "R": "RAINY"}
# fração da altura da caixa, do topo: 1.0 é a base, 0.5 o centro (parâmetro altura_ponto_referencia)
PONTOS = {
    "base": lambda c: ponto_na_caixa(*c[:4], altura=1.0),
    "75%": lambda c: ponto_na_caixa(*c[:4], altura=0.75),
    "centro": lambda c: ponto_na_caixa(*c[:4], altura=0.5),
}


def carregar_marcacoes(pasta: Path) -> pd.DataFrame:
    m = pd.read_csv(pasta / "CNRPark+EXT.csv", dtype=str)
    m = m[m["camera"].str.isdigit()].copy()  # só o subconjunto CNR-EXT, que tem as fotos inteiras
    m["camera"] = m["camera"].astype(int)
    m["slot_id"] = m["slot_id"].astype(int)
    m["foto"] = m["datetime"].str.replace(".", "", regex=False)
    m["real"] = m["occupancy"].map({"1": "ocupada", "0": "livre"})
    return m[["camera", "foto", "weather", "slot_id", "real"]]


def carregar_vagas(pasta: Path, camera: int) -> list[Vaga]:
    vagas = []
    for _, s in pd.read_csv(pasta / f"camera{camera}.csv").iterrows():
        x, y, w, h = s.X * ESCALA, s.Y * ESCALA, s.W * ESCALA, s.H * ESCALA
        vagas.append(Vaga(str(s.SlotId), "carro", [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]))
    return vagas


def detectar_fotos(pasta: Path, fotos: pd.DataFrame, tamanho: int, parametros: dict, confianca_base: float) -> dict:
    """Caixas detectadas por foto com a menor confiança pedida, guardadas em cache
    com a confiança de cada uma, para testar limiares maiores sem repetir o YOLO."""
    cache = pasta / f"deteccoes_{tamanho}_conf{round(confianca_base * 100):02d}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    from software.deteccao.detector import Detector

    detector = Detector(parametros["modelo"], confianca_base, parametros["classes_veiculo"], tamanho)
    caixas = {}
    for i, f in enumerate(fotos.itertuples(), 1):
        chave = f"{f.camera}/{f.foto}"
        img = cv2.imread(str(pasta / "FULL_IMAGE_1000x750" / PASTA_CLIMA[f.weather] / f.foto[:10] /
                             f"camera{f.camera}" / f"{f.foto}.jpg"))
        if img is None:
            continue
        caixas[chave] = [[d.x1, d.y1, d.x2, d.y2, d.confianca] for d in detector.detectar(img)]
        if i % 250 == 0:
            print(f"  entrada {tamanho}: {i}/{len(fotos)} fotos")
    cache.write_text(json.dumps(caixas))
    return caixas


def comparar(marcacoes: pd.DataFrame, vagas_camera: dict, caixas: dict, ponto, confianca: float) -> pd.DataFrame:
    previstos = {}
    for chave, lista in caixas.items():
        camera = int(chave.split("/")[0])
        monitor = MonitorVagas(vagas_camera[camera], segundos_para_ocupar=0, presenca_minima=1.0,
                               segundos_para_liberar=0, limite_s=float("inf"))
        monitor.atualizar([ponto(c) for c in lista if c[4] >= confianca], t=0)
        for e in monitor.estados:
            previstos[(chave, int(e.vaga.id))] = "livre" if e.status == LIVRE else "ocupada"
    chaves = marcacoes["camera"].astype(str) + "/" + marcacoes["foto"]
    resultado = marcacoes.assign(status=marcacoes["real"])
    resultado["status_sistema"] = [previstos.get((k, s)) for k, s in zip(chaves, marcacoes["slot_id"])]
    return resultado.dropna(subset=["status_sistema"])


def tabela(juntos: pd.DataFrame, coluna: str | None) -> pd.DataFrame:
    grupos = [("todas", juntos)] if coluna is None else juntos.groupby(coluna)
    linhas = []
    for nome, g in grupos:
        m = calcular_metricas(g)
        linhas.append({coluna or "grupo": nome, "verificacoes": m["verificacoes"],
                       "acerto_pct": round(100 * m["acerto"], 1),
                       "precisao_pct": round(100 * m["precisao_ocupada"], 1),
                       "revocacao_pct": round(100 * m["revocacao_ocupada"], 1)})
    return pd.DataFrame(linhas)


def main():
    parser = argparse.ArgumentParser(description="Mede o acerto por vaga no CNRPark-EXT.")
    parser.add_argument("pasta", type=Path, help="pasta com CNRPark+EXT.csv, camera*.csv e FULL_IMAGE_1000x750")
    parser.add_argument("--tamanhos", type=int, nargs="+", default=[1280])
    parser.add_argument("--confiancas", type=float, nargs="+", help="padrão: confianca_minima dos parâmetros")
    parser.add_argument("--parametros", type=Path, default=Path("config/parametros.json"))
    parser.add_argument("--saida", type=Path, default=Path("data/cnrpark_resultado.csv"))
    args = parser.parse_args()

    parametros = json.loads(args.parametros.read_text(encoding="utf-8"))
    confiancas = args.confiancas or [parametros["confianca_minima"]]
    marcacoes = carregar_marcacoes(args.pasta)
    fotos = marcacoes[["camera", "foto", "weather"]].drop_duplicates()
    vagas_camera = {c: carregar_vagas(args.pasta, c) for c in range(1, 10)}
    print(f"{len(fotos)} fotos, {len(marcacoes)} vagas marcadas")

    resumo = []
    for tamanho in args.tamanhos:
        caixas = detectar_fotos(args.pasta, fotos, tamanho, parametros, min(confiancas))
        for confianca in confiancas:
            for nome_ponto, ponto in PONTOS.items():
                juntos = comparar(marcacoes, vagas_camera, caixas, ponto, confianca)
                juntos["clima"] = juntos["weather"].map(CLIMAS)
                print(f"\n=== entrada {tamanho}, confiança {confianca}, ponto de referência: {nome_ponto}")
                for coluna in (None, "clima", "camera"):
                    t = tabela(juntos, coluna)
                    print(t.to_string(index=False))
                    resumo.append(t.rename(columns={coluna or "grupo": "grupo"}).assign(
                        tamanho_entrada=tamanho, confianca=confianca, ponto=nome_ponto, por=coluna or "todas"))
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(resumo).to_csv(args.saida, index=False)
    print(f"\nResumo salvo em {args.saida}")


if __name__ == "__main__":
    main()
