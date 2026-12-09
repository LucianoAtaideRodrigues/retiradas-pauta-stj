"""
utils.py - Funções auxiliares usadas por várias etapas.

- baixar_json: baixa um arquivo JSON da internet, tentando de novo se falhar,
  e guarda uma cópia em disco (cache) para não baixar duas vezes.
- listar_arquivos_pacote: lista os arquivos de um conjunto de dados
  do Portal de Dados Abertos do STJ.
"""
import json
import time

import requests

import config


def baixar_json(url, arquivo_cache=None, tentativas=6, metodo="GET", corpo=None, cabecalhos=None):
    """Baixa um JSON. Se 'arquivo_cache' já existir, lê do disco em vez de baixar."""
    if arquivo_cache is not None and arquivo_cache.exists():
        return json.loads(arquivo_cache.read_text(encoding="utf-8"))

    espera = 5  # segundos
    for tentativa in range(1, tentativas + 1):
        try:
            if metodo == "GET":
                resposta = requests.get(url, timeout=120)
            else:
                resposta = requests.post(url, json=corpo, headers=cabecalhos, timeout=120)

            # 429 = servidor ocupado; 5xx = erro temporário do servidor -> tentar de novo
            if resposta.status_code == 429 or resposta.status_code >= 500:
                raise RuntimeError(f"servidor respondeu {resposta.status_code}")
            resposta.raise_for_status()
            dados = resposta.json()

            if arquivo_cache is not None:
                arquivo_cache.parent.mkdir(parents=True, exist_ok=True)
                arquivo_cache.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
            return dados

        except (requests.RequestException, RuntimeError, ValueError) as erro:
            if tentativa == tentativas:
                raise
            print(f"    tentativa {tentativa} falhou ({erro}); esperando {espera}s...")
            time.sleep(espera)
            espera = min(espera * 2, 120)  # espera cada vez maior (backoff)


def listar_arquivos_pacote(nome_pacote):
    """Devolve um dicionário {nome do arquivo: url} de um conjunto do Portal de Dados Abertos."""
    cache = config.PASTA_DADOS / "pacotes" / f"{nome_pacote}.json"
    # A lista de arquivos muda todo dia, então o cache só vale para a mesma data
    if cache.exists() and time.time() - cache.stat().st_mtime > 24 * 3600:
        cache.unlink()
    resposta = baixar_json(config.CKAN_STJ + f"package_show?id={nome_pacote}", cache)
    return {r["name"]: r["url"] for r in resposta["result"]["resources"]}
