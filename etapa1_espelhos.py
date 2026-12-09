"""
Etapa 1 - Baixar os espelhos de acórdãos do STJ.

Fonte: https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-<orgao>

ATENÇÃO: cada arquivo mensal tem o nome da data em que os dados foram
EXTRAÍDOS (ex.: 20250331.json), não da data da sessão. Um acórdão julgado
em março pode aparecer no arquivo de março, abril ou maio. Por isso
baixamos os arquivos do fim do mês escolhido e dos dois meses seguintes.
"""
import pandas as pd

import config
from utils import baixar_json, listar_arquivos_pacote


def meses_para_baixar(mes):
    """'2025-03' -> ['202503', '202504', '202505']"""
    inicio = pd.Period(mes, freq="M")
    return [(inicio + i).strftime("%Y%m") for i in range(3)]


def baixar_espelhos(mes, orgaos):
    """Baixa os espelhos e devolve uma tabela (DataFrame) com todos os acórdãos."""
    meses = meses_para_baixar(mes)
    registros = []

    for orgao in orgaos:
        arquivos = listar_arquivos_pacote(f"espelhos-de-acordaos-{orgao}")
        # Escolhe os arquivos AAAAMMDD.json cujos 6 primeiros dígitos estão em 'meses'
        escolhidos = {nome: url for nome, url in arquivos.items()
                      if nome.endswith(".json") and nome[:6] in meses}
        print(f"  {orgao}: {len(escolhidos)} arquivos -> {sorted(escolhidos)}")

        for nome, url in sorted(escolhidos.items()):
            cache = config.PASTA_DADOS / "espelhos" / orgao / nome
            for acordao in baixar_json(url, cache):
                acordao["orgao_slug"] = orgao
                acordao["arquivo_origem"] = nome
                registros.append(acordao)

    tabela = pd.DataFrame(registros)
    tabela = tabela.drop_duplicates(subset="id")  # o mesmo acórdão pode vir em dois arquivos
    print(f"  Total de acórdãos baixados: {len(tabela)}")
    return tabela


if __name__ == "__main__":
    df = baixar_espelhos(config.MES, config.ORGAOS_ESCOLHIDOS)
    print(df[["numeroRegistro", "siglaClasse", "dataDecisao"]].head())
