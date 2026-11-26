"""Validação do sistema contra a contagem manual (plano de amostragem, item 12).

1. Gerar a planilha de contagem manual, um instante a cada 5 minutos por vaga:
   python -m software.metricas.validacao modelo data/eventos_X.csv
   Preencha a coluna `status` com `livre` ou `ocupada` assistindo ao vídeo no
   instante `tempo_video`.

2. Comparar com o sistema:
   python -m software.metricas.validacao comparar data/eventos_X.csv data/contagem_manual_X.csv

Permanência (RF07): em data/permanencias_manual_X.csv, criada pelo comando
`modelo`, anote uma linha por carro cronometrado, com a vaga e o tempo do vídeo
(H:MM:SS) da entrada e da saída. Deixe a saída vazia se o carro ainda estava lá
no fim. Depois:
   python -m software.metricas.validacao permanencia data/eventos_X.csv data/permanencias_manual_X.csv
"""

import argparse
from pathlib import Path

import pandas as pd

OCUPADA = "ocupada"
META_ERRO_PERMANENCIA_S = 120  # RF07: erro médio absoluto de até 2 minutos
COLUNAS_PERMANENCIA = ["vaga", "entrada", "saida"]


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


def permanencias_do_sistema(eventos: pd.DataFrame) -> list[dict]:
    """Uma linha por permanência: começa na mudança para ocupada e termina na
    mudança para livre ou, se o veículo ficou, no fim da sessão (saída vazia)."""
    permanencias, abertas = [], {}
    for e in eventos.itertuples():
        if e.evento == "mudanca" and e.status == OCUPADA:
            abertas[e.vaga] = e.t_video_s
        elif e.vaga in abertas and (e.evento, e.status) == ("mudanca", "livre"):
            permanencias.append({"vaga": e.vaga, "entrada": abertas.pop(e.vaga), "saida": e.t_video_s,
                                 "fim": e.t_video_s})
        elif e.vaga in abertas and e.evento == "fim_sessao":
            permanencias.append({"vaga": e.vaga, "entrada": abertas.pop(e.vaga), "saida": None, "fim": e.t_video_s})
    return permanencias


def _segundos(texto: str) -> int:
    partes = texto.strip().split(":")
    if len(partes) != 3 or not all(p.isdigit() for p in partes):
        raise ValueError(f"Horário '{texto}' inválido: use o tempo do vídeo como H:MM:SS")
    h, m, s = (int(p) for p in partes)
    return 3600 * h + 60 * m + s


def ler_permanencias_manual(caminho: Path) -> pd.DataFrame:
    # o Excel em português separa por ponto e vírgula
    with open(caminho, encoding="utf-8-sig") as arquivo:
        separador = ";" if ";" in arquivo.readline() else ","
    manual = pd.read_csv(caminho, sep=separador, dtype=str, encoding="utf-8-sig").fillna("")
    if list(manual.columns) != COLUNAS_PERMANENCIA:
        raise ValueError(f"{caminho}: as colunas devem ser {', '.join(COLUNAS_PERMANENCIA)}")
    return manual


def comparar_permanencias(eventos: pd.DataFrame, manual: pd.DataFrame) -> pd.DataFrame:
    """Pareia cada permanência cronometrada com a do sistema na mesma vaga que
    mais se sobrepõe a ela. Cada uma é usada no máximo uma vez."""
    sistema = permanencias_do_sistema(eventos)
    fim_sessao = eventos.loc[eventos["evento"] == "fim_sessao", "t_video_s"].max()
    reais = []
    for m in manual.itertuples():
        entrada = _segundos(m.entrada)
        saida = _segundos(m.saida) if m.saida.strip() else None
        reais.append({"vaga": m.vaga.strip(), "entrada": entrada, "saida": saida,
                      "fim": fim_sessao if saida is None else saida})

    sobreposicoes = sorted(
        ((min(r["fim"], s["fim"]) - max(r["entrada"], s["entrada"]), i, j)
         for i, r in enumerate(reais) for j, s in enumerate(sistema) if r["vaga"] == s["vaga"]),
        reverse=True)
    pares, usadas = {}, set()
    for sobreposicao, i, j in sobreposicoes:
        if sobreposicao > 0 and i not in pares and j not in usadas:
            pares[i] = j
            usadas.add(j)

    linhas = []
    for i, r in enumerate(reais):
        linha = {"vaga": r["vaga"], "situacao": "perdida", "entrada_manual_s": r["entrada"],
                 "duracao_manual_s": r["fim"] - r["entrada"]}
        if i in pares:
            s = sistema[pares[i]]
            linha.update(situacao="encontrada", entrada_sistema_s=s["entrada"],
                         duracao_sistema_s=s["fim"] - s["entrada"], erro_entrada_s=s["entrada"] - r["entrada"],
                         erro_duracao_s=(s["fim"] - s["entrada"]) - (r["fim"] - r["entrada"]))
            if r["saida"] is not None and s["saida"] is not None:
                linha["erro_saida_s"] = s["saida"] - r["saida"]
        linhas.append(linha)
    # o que o sistema viu e ninguém cronometrou: só conta, porque a amostra manual pode ser parcial
    linhas += [{"vaga": s["vaga"], "situacao": "a_mais", "entrada_sistema_s": s["entrada"],
                "duracao_sistema_s": s["fim"] - s["entrada"]}
               for j, s in enumerate(sistema) if j not in usadas]
    colunas = ["vaga", "situacao", "entrada_manual_s", "entrada_sistema_s", "duracao_manual_s",
               "duracao_sistema_s", "erro_entrada_s", "erro_saida_s", "erro_duracao_s"]
    return pd.DataFrame(linhas, columns=colunas)


def resumir_permanencias(tabela: pd.DataFrame) -> dict:
    contagem = tabela["situacao"].value_counts()
    erros = tabela.loc[tabela["situacao"] == "encontrada", "erro_duracao_s"].abs()
    return {
        "cronometradas": int(contagem.get("encontrada", 0) + contagem.get("perdida", 0)),
        "encontradas": int(contagem.get("encontrada", 0)),
        "perdidas": int(contagem.get("perdida", 0)),
        "a_mais": int(contagem.get("a_mais", 0)),
        "erro_medio_s": float(erros.mean()) if len(erros) else None,
        "erro_maximo_s": float(erros.max()) if len(erros) else None,
    }


def imprimir_permanencias(eventos_csv: Path, manual_csv: Path):
    tabela = comparar_permanencias(pd.read_csv(eventos_csv), ler_permanencias_manual(manual_csv))
    r = resumir_permanencias(tabela)
    print(f"Permanências cronometradas: {r['cronometradas']} | encontradas: {r['encontradas']} | "
          f"perdidas: {r['perdidas']} | do sistema sem par: {r['a_mais']}")
    if r["erro_medio_s"] is not None:
        print(f"Erro médio absoluto da duração: {r['erro_medio_s'] / 60:.1f} min "
              f"(meta do RF07: {META_ERRO_PERMANENCIA_S / 60:.0f} min) | maior erro: {r['erro_maximo_s'] / 60:.1f} min")
    saida = manual_csv.with_name(manual_csv.stem + "_comparacao.csv")
    tabela.to_csv(saida, index=False)
    print(f"Comparação linha a linha salva em {saida}")


def main():
    parser = argparse.ArgumentParser(description="Validação contra a contagem manual.")
    sub = parser.add_subparsers(dest="comando", required=True)
    p_modelo = sub.add_parser("modelo", help="gera a planilha de contagem manual em branco")
    p_modelo.add_argument("eventos", type=Path)
    p_modelo.add_argument("--intervalo-min", type=float, default=5)
    p_comparar = sub.add_parser("comparar", help="compara o sistema com a contagem manual preenchida")
    p_comparar.add_argument("eventos", type=Path)
    p_comparar.add_argument("manual", type=Path)
    p_permanencia = sub.add_parser("permanencia", help="compara com as permanências cronometradas à mão")
    p_permanencia.add_argument("eventos", type=Path)
    p_permanencia.add_argument("manual", type=Path)
    args = parser.parse_args()

    if args.comando == "permanencia":
        imprimir_permanencias(args.eventos, args.manual)
        return
    eventos = pd.read_csv(args.eventos)
    if args.comando == "modelo":
        saida = args.eventos.with_name(args.eventos.name.replace("eventos_", "contagem_manual_"))
        gerar_modelo(eventos, args.intervalo_min).to_csv(saida, index=False)
        print(f"Planilha de contagem manual salva em {saida}")
        permanencias = args.eventos.with_name(args.eventos.name.replace("eventos_", "permanencias_manual_"))
        if not permanencias.exists():  # nunca apagar o que já foi cronometrado
            permanencias.write_text(",".join(COLUNAS_PERMANENCIA) + "\n", encoding="utf-8")
            print(f"Planilha de permanências (em branco) salva em {permanencias}")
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
