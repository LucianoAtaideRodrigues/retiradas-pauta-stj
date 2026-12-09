"""
Etapa 3 - Procurar, no texto do acórdão, menções a retirada de pauta,
pedido de vista, adiamento etc.

Também marcamos a classe "RtPaut", que é como o STJ registra o
pedido de retirada de pauta feito pelas partes
(ex.: "AgInt nos EDcl no RtPaut no REsp").
"""
import re
import unicodedata

import pandas as pd

TERMOS = {
    "retirada_de_pauta": r"retirad[ao]\s+de\s+pauta",
    "classe_rtpaut": r"\brtpaut\b",
    "pedido_de_vista": r"pedido\s+de\s+vista|voto[- ]vista",
    "adiamento": r"\badiad[ao]\b|\badiamento\b",
    "oposicao_julgamento_virtual": r"oposi[cç][aã]o\s+ao\s+julgamento\s+virtual",
    "sessao_presencial": r"sess[aã]o\s+presencial",
}


def sem_acento(texto):
    """'Sessão' -> 'sessao' (facilita a busca)."""
    texto = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in texto if not unicodedata.combining(c)).lower()


def buscar_mencoes(tabela):
    tabela = tabela.copy()
    campos = ["siglaClasse", "ementa", "decisao", "notas", "informacoesComplementares"]
    texto = tabela[[c for c in campos if c in tabela.columns]].fillna("").astype(str).agg(" ".join, axis=1)
    texto = texto.map(sem_acento)

    for nome, padrao in TERMOS.items():
        tabela[f"mencao_{nome}"] = texto.str.contains(sem_acento(padrao), regex=True)

    colunas = [f"mencao_{n}" for n in TERMOS]
    tabela["mencoes_no_texto"] = tabela[colunas].apply(
        lambda linha: ", ".join(n for n, achou in zip(TERMOS, linha) if achou), axis=1)
    print(f"  Acórdãos com alguma menção no texto: {(tabela['mencoes_no_texto'] != '').sum()}")
    return tabela


if __name__ == "__main__":
    exemplo = pd.DataFrame({"siglaClasse": ["AgInt no RtPaut no REsp"], "decisao": ["Retirada de pauta"]})
    print(buscar_mencoes(exemplo).T)
