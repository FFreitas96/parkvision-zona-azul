"""Resumo de ocupação e permanência por vaga a partir do CSV de eventos (RF09).

Uso: python -m software.metricas.resumo data/eventos_AAAAMMDD_HHMMSS.csv
"""

import argparse
from pathlib import Path

import pandas as pd


def gerar_resumo(eventos: pd.DataFrame) -> pd.DataFrame:
    """Permanências são as linhas `mudanca` para livre (veículo saiu) e as linhas
    `fim_sessao` de vagas ainda ocupadas (veículo ainda presente no fim)."""
    linhas = []
    for vaga, g in eventos.groupby("vaga", sort=True):
        t0 = g.loc[g["evento"] == "inicio_sessao", "t_video_s"].iloc[0]
        tf = g.loc[g["evento"] == "fim_sessao", "t_video_s"].iloc[0]
        saidas = (g["evento"] == "mudanca") & (g["status"] == "livre")
        presentes_no_fim = (g["evento"] == "fim_sessao") & (g["status"] != "livre")
        permanencias = g.loc[saidas | presentes_no_fim, "permanencia_s"]
        duracao = tf - t0
        linhas.append({
            "vaga": vaga,
            "tipo": g["tipo"].iloc[0],
            "duracao_sessao_min": round(duracao / 60, 1),
            "ocupacao_pct": round(100 * permanencias.sum() / duracao, 1) if duracao > 0 else 0.0,
            "permanencias": len(permanencias),
            "permanencia_media_min": round(permanencias.mean() / 60, 1) if len(permanencias) else 0.0,
            "acima_limite": int(((g["evento"] == "mudanca") & (g["status"] == "excedida")).sum()),
        })
    return pd.DataFrame(linhas)


def imprimir_resumo(resumo: pd.DataFrame) -> None:
    print(resumo.to_string(index=False))
    if len(resumo):
        print(f"\nOcupação média do trecho: {resumo['ocupacao_pct'].mean():.1f}%")


def main():
    parser = argparse.ArgumentParser(description="Gera o resumo de ocupação a partir do CSV de eventos.")
    parser.add_argument("eventos", type=Path, help="CSV de eventos gerado pelo executar")
    args = parser.parse_args()
    resumo = gerar_resumo(pd.read_csv(args.eventos))
    saida = args.eventos.with_name(args.eventos.name.replace("eventos_", "resumo_"))
    resumo.to_csv(saida, index=False)
    imprimir_resumo(resumo)
    print(f"Resumo salvo em {saida}")


if __name__ == "__main__":
    main()
