"""
Etapa 5 - Buscar os andamentos (movimentos) de cada processo no DataJud (CNJ).

Documentação: https://datajud-wiki.cnj.jus.br/api-publica/
Cada processo do STJ no DataJud tem o identificador "STJ_SUP_<número CNJ com 20 dígitos>".
Pedimos 50 processos por vez (_mget), o que é rápido e não sobrecarrega a API.
"""
import json

import config
from utils import baixar_json

TAMANHO_LOTE = 50


def buscar_andamentos(numeros_cnj):
    """Recebe uma lista de números CNJ e devolve {número: lista de movimentos ou None}."""
    numeros = sorted({n for n in numeros_cnj if isinstance(n, str)})  # ignora os vazios (NaN)
    pasta = config.PASTA_DADOS / "datajud"
    pasta.mkdir(parents=True, exist_ok=True)

    faltam = [n for n in numeros if not (pasta / f"{n}.json").exists()]
    cabecalhos = {"Authorization": f"APIKey {config.DATAJUD_CHAVE}",
                  "Content-Type": "application/json"}

    for inicio in range(0, len(faltam), TAMANHO_LOTE):
        lote = faltam[inicio:inicio + TAMANHO_LOTE]
        print(f"    DataJud: lote {inicio // TAMANHO_LOTE + 1} ({len(lote)} processos)")
        resposta = baixar_json(config.DATAJUD_URL, metodo="POST", cabecalhos=cabecalhos,
                               corpo={"ids": [f"STJ_SUP_{n}" for n in lote]})
        for doc in resposta["docs"]:
            numero = doc["_id"].replace("STJ_SUP_", "")
            movimentos = doc["_source"].get("movimentos", []) if doc.get("found") else None
            (pasta / f"{numero}.json").write_text(json.dumps(movimentos, ensure_ascii=False),
                                                  encoding="utf-8")

    resultado = {n: json.loads((pasta / f"{n}.json").read_text(encoding="utf-8")) for n in numeros}
    achados = sum(1 for m in resultado.values() if m is not None)
    print(f"  Processos encontrados no DataJud: {achados} de {len(numeros)}")
    return resultado
