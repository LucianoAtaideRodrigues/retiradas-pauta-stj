"""
Etapa 4 - Descobrir o número CNJ de cada processo.

Por quê? Os espelhos trazem o NÚMERO DE REGISTRO do STJ (ex.: 202402999577),
mas o DataJud usa o NÚMERO ÚNICO do CNJ (ex.: 0299957-93.2024.3.00.0000).
Na maioria dos casos o STJ mantém o número CNJ do tribunal de origem,
então não dá para "calcular" um a partir do outro.

Caminho usado (duas fontes dos Dados Abertos do STJ):
  a) Íntegras do DJe ("metadados" do dia em que o acórdão foi publicado)
     -> traz o registro e a DATA DE DISTRIBUIÇÃO do processo;
  b) Atas de distribuição daquele dia
     -> traz o registro e o NÚMERO ÚNICO (CNJ).

Limite: as atas começam em 30/06/2023. Para processos mais antigos,
tentamos uma terceira fonte:
  c) Acervo em tramitação (lista dos processos que ainda tramitam no STJ)
     -> traz o registro e o número único. Baixado uma vez só (~80 MB).
"""
import gzip
import json
import re
from datetime import timedelta

import pandas as pd
import requests

import config
from utils import baixar_json, listar_arquivos_pacote

PRIMEIRA_ATA = pd.Timestamp("2023-06-30")
PACOTE_ACERVO = "acervo-em-tramitacao"


def so_digitos(texto):
    return re.sub(r"\D", "", str(texto)).zfill(20)


def resumo_acervo():
    """Baixa o acervo em tramitação uma vez e guarda só {registro: número CNJ}."""
    cache = config.PASTA_DADOS / "resumos" / "acervo.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    arquivos = listar_arquivos_pacote(PACOTE_ACERVO)
    nome = sorted(n for n in arquivos if n.startswith("processos_tramitando"))[-1]
    print(f"    baixando {nome} (~80 MB, só na primeira vez)...")
    bruto = requests.get(arquivos[nome], timeout=900).content
    resumo = {str(r["numeroRegistro"]): so_digitos(r["numeroUnico"])
              for r in json.loads(gzip.decompress(bruto))
              if r.get("numeroRegistro") and r.get("numeroUnico")}
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(resumo), encoding="utf-8")
    return resumo


def resumo_do_dia(prefixo, data, arquivos, campos_valor):
    """Baixa o arquivo de um dia e guarda só {registro: valor}.
    O resumo é pequeno e não guarda os nomes das partes."""
    dia = data.strftime("%Y%m%d")
    cache = config.PASTA_DADOS / "resumos" / f"{prefixo}{dia}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))

    nome = next((n for n in arquivos if n.startswith(prefixo + dia)), None)
    resumo = {}
    if nome is not None:
        for r in baixar_json(arquivos[nome]):          # arquivo completo (não é guardado)
            valor = next((r.get(c) for c in campos_valor if r.get(c)), None)
            if r.get("numeroRegistro") and valor:
                resumo[str(r["numeroRegistro"])] = str(valor)

    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(resumo), encoding="utf-8")
    return resumo


def descobrir_numero_cnj(tabela):
    tabela = tabela.copy()
    integras = listar_arquivos_pacote(config.PACOTE_INTEGRAS)
    atas = listar_arquivos_pacote(config.PACOTE_ATAS)
    acervo = resumo_acervo()

    numeros, situacoes = [], []
    pares = zip(tabela["numeroRegistro"].astype(str), tabela["data_publicacao"])
    for i, (registro, publicacao) in enumerate(pares, 1):
        print(f"    [{i}/{len(tabela)}] registro {registro}")
        numero, situacao = None, "não achado nas íntegras"

        # a) data de distribuição: procura no dia da publicação e nos dias próximos
        distribuicao = None
        if pd.notna(publicacao):
            for desloc in [0, -1, 1, -2, 2, 3]:
                resumo = resumo_do_dia("metadados", publicacao + timedelta(days=desloc),
                                       integras, ["dataDistribuição", "dataDistribuicao"])
                if registro in resumo:
                    distribuicao = pd.Timestamp(resumo[registro][:10])
                    break

        # b) número único na ata do dia da distribuição (ou do dia seguinte/anterior)
        if distribuicao is not None:
            if distribuicao < PRIMEIRA_ATA:
                situacao = "distribuído antes de 30/06/2023 (sem ata)"
            else:
                situacao = "não achado na ata"
                for desloc in [0, 1, -1]:
                    resumo = resumo_do_dia("ata", distribuicao + timedelta(days=desloc),
                                           atas, ["numeroUnico"])
                    if registro in resumo:
                        numero, situacao = so_digitos(resumo[registro]), "ok (ata)"
                        break
        # c) se não achou, tenta o acervo em tramitação
        if numero is None and registro in acervo:
            numero, situacao = acervo[registro], "ok (acervo em tramitação)"
        numeros.append(numero)
        situacoes.append(situacao)

    tabela["numero_cnj"] = numeros
    tabela["situacao_numero_cnj"] = situacoes
    print(f"  Número CNJ encontrado para {tabela['numero_cnj'].notna().sum()} de {len(tabela)} processos")
    return tabela
