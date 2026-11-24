"""Validação do sistema contra a contagem manual (plano de amostragem, item 12).

1. Gerar a planilha de contagem manual, um instante a cada 5 minutos por vaga:
   python -m software.metricas.validacao modelo data/eventos_X.csv
   Preencha a coluna `status` com `livre` ou `ocupada` assistindo ao vídeo no
   instante `tempo_video`.

2. Comparar com o sistema:
   python -m software.metricas.validacao comparar data/eventos_X.csv data/contagem_manual_X.csv
"""

import argparse
from pathlib import Path

import pandas as pd

OCUPADA = "ocupada"


def gerar_modelo(eventos: pd.DataFrame, intervalo_min: float) -> pd.DataFrame:
    inicio = eventos[eventos["evento"] == "inicio_sessao"]
    t0 = inicio["t_video_s"].iloc[0]
    tf = eventos.loc[eventos["evento"] == "fim_sessao", "t_video_s"].iloc[0]
    data0 = pd.Timestamp(inicio["data_hora"].iloc[0]) - pd.Timedelta(seconds=t0)
    linhas = []
    t = t0 + intervalo_min * 60
    while t <= tf:
        for vaga in inicio["vaga"]:
            h, resto = divmod(int(t), 3600)
            linhas.append({
                "t_video_s": t,
                "tempo_video": f"{h:02d}:{resto // 60:02d}:{resto % 60:02d}",
                "data_hora": (data0 + pd.Timedelta(seconds=t)).isoformat(sep=" "),
                "vaga": vaga,
                "status": "",
            })
        t += intervalo_min * 60
    return pd.DataFrame(linhas)


def status_do_sistema(eventos: pd.DataFrame, manual: pd.DataFrame) -> pd.DataFrame:
    """Para cada linha da contagem manual, o status do sistema naquele instante
    (último evento da vaga com t_video_s menor ou igual). Excedida conta como ocupada."""
    sistema = eventos[["t_video_s", "vaga", "status"]].rename(columns={"status": "status_sistema"})
    sistema = sistema.sort_values("t_video_s", kind="stable")
    manual = manual.sort_values("t_video_s", kind="stable")
    juntos = pd.merge_asof(manual, sistema, on="t_video_s", by="vaga", direction="backward")
    juntos["status_sistema"] = juntos["status_sistema"].replace({"excedida": OCUPADA})
    return juntos


def calcular_metricas(juntos: pd.DataFrame) -> dict:
    real = juntos["status"] == OCUPADA
    previsto = juntos["status_sistema"] == OCUPADA
    vp = int((real & previsto).sum())
    fp = int((~real & previsto).sum())
    fn = int((real & ~previsto).sum())
    vn = int((~real & ~previsto).sum())
    total = vp + fp + fn + vn
    return {
        "verificacoes": total,
        "acerto": (vp + vn) / total if total else 0.0,
        "precisao_ocupada": vp / (vp + fp) if vp + fp else 0.0,
        "revocacao_ocupada": vp / (vp + fn) if vp + fn else 0.0,
        "vp": vp, "fp": fp, "fn": fn, "vn": vn,
    }


def ler_contagem_manual(caminho: Path) -> pd.DataFrame:
    manual = pd.read_csv(caminho, dtype={"status": str})
    manual["status"] = manual["status"].fillna("").str.strip().str.lower()
    vazias = manual["status"] == ""
    if vazias.any():
        print(f"Aviso: {int(vazias.sum())} linhas sem status preenchido foram ignoradas.")
    manual = manual[~vazias]
    invalidas = ~manual["status"].isin(["livre", OCUPADA])
    if invalidas.any():
        raise ValueError(f"Status inválidos na contagem manual: {sorted(manual.loc[invalidas, 'status'].unique())}")
    return manual


def main():
    parser = argparse.ArgumentParser(description="Validação contra a contagem manual.")
    sub = parser.add_subparsers(dest="comando", required=True)
    p_modelo = sub.add_parser("modelo", help="gera a planilha de contagem manual em branco")
    p_modelo.add_argument("eventos", type=Path)
    p_modelo.add_argument("--intervalo-min", type=float, default=5)
    p_comparar = sub.add_parser("comparar", help="compara o sistema com a contagem manual preenchida")
    p_comparar.add_argument("eventos", type=Path)
    p_comparar.add_argument("manual", type=Path)
    args = parser.parse_args()

    eventos = pd.read_csv(args.eventos)
    if args.comando == "modelo":
        saida = args.eventos.with_name(args.eventos.name.replace("eventos_", "contagem_manual_"))
        gerar_modelo(eventos, args.intervalo_min).to_csv(saida, index=False)
        print(f"Planilha de contagem manual salva em {saida}")
        return

    juntos = status_do_sistema(eventos, ler_contagem_manual(args.manual))
    m = calcular_metricas(juntos)
    print(f"Verificações: {m['verificacoes']}")
    print(f"Acerto: {100 * m['acerto']:.1f}%  (meta do RNF04: 90%)")
    print(f"Precisão (ocupada): {100 * m['precisao_ocupada']:.1f}%")
    print(f"Revocação (ocupada): {100 * m['revocacao_ocupada']:.1f}%")
    print("\nMatriz de confusão (linhas: manual, colunas: sistema)")
    print(pd.crosstab(juntos["status"], juntos["status_sistema"], rownames=["manual"], colnames=["sistema"]))
    saida = args.manual.with_name(args.manual.stem + "_comparacao.csv")
    juntos.to_csv(saida, index=False)
    print(f"\nComparação linha a linha salva em {saida}")


if __name__ == "__main__":
    main()
