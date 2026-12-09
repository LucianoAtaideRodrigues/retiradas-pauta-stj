"""
Etapa 2 - Ficar só com os acórdãos de SESSÃO VIRTUAL do mês.

Os espelhos não têm um campo "tipo de sessão". A informação está no texto
da decisão, por exemplo:
    "... em Sessão Virtual de 13/03/2025 a 19/03/2025, por unanimidade ..."
Usamos uma expressão regular (regex) para encontrar esse trecho.
"""
import re

import pandas as pd

import config

# \s+ = um ou mais espaços/quebras de linha; (\d{2}/\d{2}/\d{4}) = uma data
PADRAO_SESSAO = re.compile(
    r"sess[ãa]o\s+virtual\s+de\s+(\d{2}/\d{2}/\d{4})\s+a\s+(\d{2}/\d{2}/\d{4})",
    flags=re.IGNORECASE,
)
PADRAO_PUBLICACAO = re.compile(r"(\d{2}/\d{2}/\d{4})")


def filtrar_virtuais(tabela, mes):
    # 1) Acórdãos com data de julgamento (dataDecisao = AAAAMMDD) no mês
    tabela = tabela.copy()
    tabela["dataDecisao"] = pd.to_datetime(tabela["dataDecisao"], format="%Y%m%d", errors="coerce")
    tabela = tabela[tabela["dataDecisao"].dt.strftime("%Y-%m") == mes]

    # 2) Procura "Sessão Virtual de DD/MM/AAAA a DD/MM/AAAA" no texto da decisão
    datas = tabela["decisao"].fillna("").str.extract(PADRAO_SESSAO)
    tabela["sessao_inicio"] = pd.to_datetime(datas[0], format="%d/%m/%Y", errors="coerce")
    tabela["sessao_fim"] = pd.to_datetime(datas[1], format="%d/%m/%Y", errors="coerce")

    virtuais = tabela[tabela["sessao_fim"].notna()].copy()

    # 3) Data de publicação ("DJEN DATA:25/03/2025" -> 2025-03-25), usada na etapa 4
    pub = virtuais["dataPublicacao"].fillna("").str.extract(PADRAO_PUBLICACAO)[0]
    virtuais["data_publicacao"] = pd.to_datetime(pub, format="%d/%m/%Y", errors="coerce")

    print(f"  Acórdãos do mês: {len(tabela)} | em sessão virtual: {len(virtuais)}")
    return virtuais


if __name__ == "__main__":
    from etapa1_espelhos import baixar_espelhos
    df = filtrar_virtuais(baixar_espelhos(config.MES, config.ORGAOS_ESCOLHIDOS), config.MES)
    print(df[["numeroRegistro", "sessao_inicio", "sessao_fim"]].head())
