"""
Etapa 6 - Analisar a trajetória de pauta de cada processo e gerar a planilha.

O DataJud junta no mesmo número CNJ todos os recursos do processo no STJ
(REsp, AgInt, EDcl...). Para não misturar a pauta de um recurso anterior
com a do recurso julgado na sessão virtual, olhamos só o "ciclo" do recurso:
os movimentos DEPOIS do último julgamento anterior à sessão (e, no máximo,
JANELA_DIAS dias antes do fim da sessão).

Dentro desse ciclo contamos:
  - inclusões em pauta (código 417), contando cada dia uma vez só
  - retiradas (12309 ou 897)
  - adiamentos (12106) e pedidos de vista (12204)
  - certidões (581 + complemento "Certidão") até 3 dias depois de uma retirada
"saiu_de_pauta" = houve retirada, adiamento ou vista, OU 2+ inclusões em pauta.

"Julgamento" = qualquer movimento do ramo 193 (Julgamento) da Tabela
Processual Unificada (TPU) do CNJ, como Não-Provimento (239) ou
Não Conhecimento de recurso (235).
"""
import io
from datetime import timedelta

import pandas as pd
import requests

import config

URL_TPU = "https://dpj.cnj.jus.br/sgt/api/v1.0/movimentos.csv"


def codigos_de_julgamento():
    """Baixa a tabela de movimentos do CNJ (uma vez) e devolve os códigos do ramo 'Julgamento' (193)."""
    arquivo = config.PASTA_DADOS / "tpu_movimentos.csv"
    if not arquivo.exists():
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_bytes(requests.get(URL_TPU, timeout=120).content)
    tpu = pd.read_csv(arquivo, sep=";", dtype=str)
    pai = dict(zip(tpu["codigo"], tpu["cod_pai"].str.replace(".0", "", regex=False)))

    def esta_no_ramo(codigo):
        for _ in range(20):              # sobe na árvore até a raiz
            if codigo == "193":
                return True
            codigo = pai.get(codigo)
            if not isinstance(codigo, str):
                return False
        return False

    return {int(c) for c in tpu["codigo"] if esta_no_ramo(c)}


COD_JULGAMENTO = codigos_de_julgamento()


def data_do_movimento(mov):
    return pd.Timestamp(mov["dataHora"][:10])


def eh_certidao(mov):
    if mov.get("codigo") != config.COD_DOCUMENTO:
        return False
    return any("certid" in str(c).lower() for c in mov.get("complementosTabelados", []))


def analisar_um_processo(movimentos, sessao_fim):
    """Devolve um dicionário com as datas e indicadores de um processo."""
    inicio_janela = sessao_fim - timedelta(days=config.JANELA_DIAS)
    antes_da_sessao = [m for m in movimentos if data_do_movimento(m) < sessao_fim]

    # Último julgamento ANTES da sessão = fim do recurso anterior; o ciclo começa depois dele
    julgamentos = [m["dataHora"] for m in antes_da_sessao if m.get("codigo") in COD_JULGAMENTO]
    inicio_ciclo = max(julgamentos) if julgamentos else ""

    na_janela = sorted((m for m in antes_da_sessao
                        if data_do_movimento(m) >= inicio_janela and m["dataHora"] > inicio_ciclo),
                       key=lambda m: m["dataHora"])

    def datas(codigos):
        return [data_do_movimento(m) for m in na_janela if m.get("codigo") in codigos]

    # Duas inclusões no mesmo dia = dois recursos do processo na mesma pauta, não uma reinclusão.
    # Por isso contamos as inclusões por DIA (sem repetir datas).
    inclusoes = sorted(set(datas(config.COD_INCLUSAO_PAUTA)))
    retiradas = datas(config.COD_RETIRADA)
    adiamentos, vistas = datas(config.COD_ADIAMENTO), datas(config.COD_VISTA)
    certidoes = [data_do_movimento(m) for m in movimentos if eh_certidao(m)]
    certidoes_retirada = sorted({c for c in certidoes for r in retiradas
                                 if timedelta(0) <= c - r <= timedelta(days=3)})

    def texto(lista):
        return "; ".join(d.strftime("%d/%m/%Y") for d in lista)

    codigos_pauta = (config.COD_INCLUSAO_PAUTA | config.COD_RETIRADA
                     | config.COD_ADIAMENTO | config.COD_VISTA)
    return {
        "julgamento_anterior": inicio_ciclo[:10],
        "n_inclusoes_pauta": len(inclusoes),
        "datas_inclusao": texto(inclusoes),
        "datas_retirada": texto(retiradas),
        "datas_adiamento": texto(adiamentos),
        "datas_vista": texto(vistas),
        "certidao_ate_3_dias_da_retirada": texto(certidoes_retirada),
        "saiu_de_pauta": bool(retiradas or adiamentos or vistas or len(inclusoes) >= 2),
        "sequencia_pauta": " | ".join(f"{data_do_movimento(m):%d/%m/%Y} {m['codigo']} {m.get('nome', '')}"
                                      for m in na_janela if m.get("codigo") in codigos_pauta),
    }


def montar_tabela(tabela, andamentos):
    linhas = []
    for _, proc in tabela.iterrows():
        movimentos = andamentos.get(proc["numero_cnj"])
        info = {"encontrado_datajud": movimentos is not None}
        if movimentos is not None:
            info.update(analisar_um_processo(movimentos, proc["sessao_fim"]))
        linhas.append(info)

    resultado = pd.concat([tabela.reset_index(drop=True), pd.DataFrame(linhas)], axis=1)
    resultado["link_consulta_stj"] = ("https://processo.stj.jus.br/processo/pesquisa/?num_registro="
                                      + resultado["numeroRegistro"].astype(str))
    return resultado


def salvar_planilha(resultado, mes, sufixo=""):
    colunas = ["orgao_slug", "numeroRegistro", "numero_cnj", "situacao_numero_cnj", "siglaClasse",
               "ministroRelator", "sessao_inicio", "sessao_fim", "encontrado_datajud",
               "julgamento_anterior", "saiu_de_pauta", "n_inclusoes_pauta", "datas_inclusao", "datas_retirada",
               "datas_adiamento", "datas_vista", "certidao_ate_3_dias_da_retirada",
               "mencoes_no_texto", "sequencia_pauta", "link_consulta_stj", "ementa"]
    resultado = resultado.reindex(columns=colunas)
    retiradas = resultado[resultado["saiu_de_pauta"] == True]  # noqa: E712

    resumo = resultado.groupby("orgao_slug").agg(
        acordaos_virtuais=("numeroRegistro", "count"),
        com_numero_cnj=("numero_cnj", "count"),
        encontrados_datajud=("encontrado_datajud", "sum"),
        sairam_de_pauta=("saiu_de_pauta", "sum"),
        com_retirada=("datas_retirada", lambda s: (s.fillna("") != "").sum()),
    ).reset_index()

    config.PASTA_SAIDA.mkdir(exist_ok=True)
    arquivo = config.PASTA_SAIDA / f"retiradas_{mes}{sufixo}.xlsx"

    def gravar(caminho):
        with pd.ExcelWriter(caminho) as planilha:
            retiradas.to_excel(planilha, sheet_name="sairam_de_pauta", index=False)
            resultado.to_excel(planilha, sheet_name="todos_virtuais", index=False)
            resumo.to_excel(planilha, sheet_name="resumo", index=False)

    try:
        gravar(arquivo)
    except PermissionError:
        # Acontece quando a planilha está aberta no Excel: salva com outro nome
        arquivo = arquivo.with_name(f"{arquivo.stem}_{pd.Timestamp.now():%H%M%S}.xlsx")
        print("  Aviso: a planilha anterior está aberta no Excel; salvando com outro nome.")
        gravar(arquivo)
    print(f"  Planilha salva em: {arquivo}")
    print(f"  Processos que saíram de pauta: {len(retiradas)}")
    return arquivo
