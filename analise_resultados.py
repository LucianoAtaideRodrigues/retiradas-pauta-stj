"""
analise_resultados.py - Análise das três rodadas completas do programa.

Lê as planilhas geradas pelo main.py (aba todos_virtuais), remove registros
repetidos, calcula as tabelas do relatório e desenha os gráficos.

Uso:
    pip install matplotlib   (além do requirements.txt)
    python analise_resultados.py

Saídas:
    relatorio/figuras/*.png
    relatorio/tabelas.md
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).parent
PASTA_RES = BASE / "resultados"
PASTA_FIG = BASE / "relatorio" / "figuras"
ARQ_TABELAS = BASE / "relatorio" / "tabelas.md"

RODADAS = {
    "4ª Turma, mar/2025": "retiradas_2025-03_quarta_turma_completo.xlsx",
    "3ª Turma, jun/2026": "retiradas_2026-06_terceira_turma_completo.xlsx",
    "3ª Turma, out/2026": "retiradas_2026-10_terceira_turma_completo.xlsx",
}
CORES = ["#257de0", "#f47230", "#00b894"]  # uma cor fixa por rodada
TINTA, TINTA2, GRADE = "#191919", "#666666", "#e6e6e6"


def ler(arquivo):
    t = pd.read_excel(PASTA_RES / arquivo, sheet_name="todos_virtuais")
    antes = len(t)
    # O mesmo acórdão pode vir em dois arquivos mensais de espelhos
    # (o STJ nomeia o arquivo pela data de extração). Fica só uma linha.
    t = t.drop_duplicates(["numeroRegistro", "siglaClasse", "sessao_inicio"])
    t.attrs["repetidos"] = antes - len(t)
    return t


def funil(t):
    achados = t[t["encontrado_datajud"] == True]
    marcados = achados[achados["saiu_de_pauta"] == 1]
    return {
        "linhas_originais": len(t) + t.attrs["repetidos"],
        "repetidos_removidos": t.attrs["repetidos"],
        "acordaos_virtuais": len(t),
        "com_numero_cnj": t["situacao_numero_cnj"].str.startswith("ok").sum(),
        "encontrados_datajud": len(achados),
        "sairam_de_pauta": len(marcados),
        "taxa_sobre_datajud_%": round(100 * len(marcados) / len(achados), 2),
        "com_movimento_retirada": marcados["datas_retirada"].notna().sum(),
        "so_reinclusao_em_pauta": (marcados["datas_retirada"].isna()).sum(),
        "com_adiamento_ou_vista": (marcados["datas_adiamento"].notna()
                                   | marcados["datas_vista"].notna()).sum(),
        "com_certidao_3_dias": marcados["certidao_ate_3_dias_da_retirada"].notna().sum(),
        "mencao_no_texto_entre_marcados": marcados["mencoes_no_texto"].notna().sum(),
        "mencao_no_texto_total": t["mencoes_no_texto"].notna().sum(),
    }


def dias_retirada_ate_sessao(t):
    """Dias entre a última retirada registrada e o início da sessão virtual."""
    m = t[(t["saiu_de_pauta"] == 1) & t["datas_retirada"].notna()].copy()
    ultima = m["datas_retirada"].str.split("; ").str[-1]
    ultima = pd.to_datetime(ultima, format="%d/%m/%Y")
    return (pd.to_datetime(m["sessao_inicio"]) - ultima).dt.days


def por_relator(t):
    achados = t[t["encontrado_datajud"] == True]
    g = achados.groupby("ministroRelator")["saiu_de_pauta"].agg(["count", "sum"])
    g.columns = ["no_datajud", "sairam"]
    g["sairam"] = g["sairam"].astype(int)
    g["taxa_%"] = (100 * g["sairam"] / g["no_datajud"]).round(1)
    return g.sort_values("taxa_%", ascending=False)


def estilo(ax):
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color(TINTA2)
    ax.tick_params(colors=TINTA2, length=0, labelsize=8)
    ax.yaxis.grid(True, color=GRADE, linewidth=0.8)
    ax.set_axisbelow(True)


def grafico_funil(tabela):
    etapas = ["acordaos_virtuais", "com_numero_cnj", "encontrados_datajud"]
    nomes = ["Acórdãos em\nsessão virtual", "Com número CNJ\nidentificado",
             "Com andamentos\nno DataJud"]
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
    largura = 0.26
    for i, (rodada, cor) in enumerate(zip(tabela.columns, CORES)):
        base = tabela.loc["acordaos_virtuais", rodada]
        pct = [100 * tabela.loc[e, rodada] / base for e in etapas]
        xs = [k + (i - 1) * (largura + 0.02) for k in range(len(etapas))]
        barras = ax.bar(xs, pct, width=largura, color=cor, label=rodada)
        ax.bar_label(barras, labels=[f"{p:.0f}%" for p in pct], padding=2,
                     fontsize=7, color=TINTA)
    ax.set_xticks(range(len(etapas)), nomes, fontsize=8, color=TINTA)
    ax.set_ylim(0, 112)
    ax.set_ylabel("% dos acórdãos da rodada", fontsize=8, color=TINTA2)
    estilo(ax)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center",
              bbox_to_anchor=(0.5, 1.13), labelcolor=TINTA)
    fig.tight_layout()
    fig.savefig(PASTA_FIG / "fig1_cobertura.png")
    plt.close(fig)


def grafico_relatores(relatores):
    fig, eixos = plt.subplots(3, 1, figsize=(7.2, 5.2), dpi=200, sharex=True)
    for ax, (rodada, g), cor in zip(eixos, relatores.items(), CORES):
        g = g[g["no_datajud"] >= 20].sort_values("taxa_%")
        nomes = [n.title().replace(" De ", " de ").replace(" Da ", " da ")
                 for n in g.index]
        barras = ax.barh(nomes, g["taxa_%"], color=cor, height=0.6)
        ax.bar_label(barras, labels=[f"{s}/{n}" for s, n in
                                     zip(g["sairam"], g["no_datajud"])],
                     padding=3, fontsize=6.5, color=TINTA2)
        ax.set_title(rodada, fontsize=8, color=TINTA, loc="left")
        ax.set_xlim(0, 15)
        ax.tick_params(labelsize=7, colors=TINTA2, length=0)
        for lado in ("top", "right", "bottom"):
            ax.spines[lado].set_visible(False)
        ax.spines["left"].set_color(TINTA2)
        ax.xaxis.grid(True, color=GRADE, linewidth=0.8)
        ax.set_axisbelow(True)
    eixos[-1].set_xlabel("% dos processos com andamentos que saiu de pauta "
                         "(rótulo: marcados/total)", fontsize=7, color=TINTA2)
    fig.tight_layout()
    fig.savefig(PASTA_FIG / "fig2_relatores.png")
    plt.close(fig)


def main():
    PASTA_FIG.mkdir(parents=True, exist_ok=True)
    dados = {rodada: ler(arq) for rodada, arq in RODADAS.items()}

    tabela = pd.DataFrame({r: funil(t) for r, t in dados.items()})
    relatores = {r: por_relator(t) for r, t in dados.items()}
    dias = pd.DataFrame({r: dias_retirada_ate_sessao(t).describe()
                         for r, t in dados.items()}).round(0)
    sessoes = {}
    for r, t in dados.items():
        rotulo = (pd.to_datetime(t["sessao_inicio"]).dt.strftime("%d/%m/%Y") + " a "
                  + pd.to_datetime(t["sessao_fim"]).dt.strftime("%d/%m/%Y"))
        sessoes[r] = rotulo.value_counts().sort_index().rename_axis("sessao")
    situacao = pd.DataFrame({r: t["situacao_numero_cnj"].value_counts()
                             for r, t in dados.items()}).fillna(0).astype(int)

    grafico_funil(tabela)
    grafico_relatores(relatores)

    partes = ["# Tabelas da análise\n", "## Funil e composição\n",
              tabela.to_markdown(), "\n\n## Situação do número CNJ\n",
              situacao.to_markdown(),
              "\n\n## Dias entre a última retirada e o início da sessão\n",
              dias.to_markdown()]
    for r in dados:
        partes += [f"\n\n## Relatores: {r}\n", relatores[r].to_markdown(),
                   f"\n\n## Sessões: {r}\n", sessoes[r].to_frame("acordaos").to_markdown()]
    ARQ_TABELAS.write_text("\n".join(partes), encoding="utf-8")
    print(tabela.to_string())
    print(f"\nTabelas em {ARQ_TABELAS}\nFiguras em {PASTA_FIG}")


if __name__ == "__main__":
    main()
