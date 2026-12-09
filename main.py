"""
main.py - Roda as 6 etapas em ordem.

Como usar:
    1) Ajuste MES, ORGAOS_ESCOLHIDOS e LIMITE_PROCESSOS no arquivo config.py
    2) No terminal, dentro desta pasta:  python main.py
"""
import config
from etapa1_espelhos import baixar_espelhos
from etapa2_virtuais import filtrar_virtuais
from etapa3_mencoes import buscar_mencoes
from etapa4_numero_cnj import descobrir_numero_cnj
from etapa5_datajud import buscar_andamentos
from etapa6_trajetoria import montar_tabela, salvar_planilha


def main():
    print(f"Mês: {config.MES} | Órgãos: {config.ORGAOS_ESCOLHIDOS}\n")

    print("Etapa 1 - Baixando os espelhos de acórdãos...")
    espelhos = baixar_espelhos(config.MES, config.ORGAOS_ESCOLHIDOS)

    print("Etapa 2 - Filtrando os julgados em sessão virtual...")
    virtuais = filtrar_virtuais(espelhos, config.MES)
    if config.LIMITE_PROCESSOS:
        virtuais = virtuais.head(config.LIMITE_PROCESSOS)
        print(f"  (demonstração: usando só os primeiros {len(virtuais)} processos)")

    print("Etapa 3 - Procurando menções no texto dos acórdãos...")
    virtuais = buscar_mencoes(virtuais)

    print("Etapa 4 - Descobrindo o número CNJ de cada processo...")
    virtuais = descobrir_numero_cnj(virtuais)

    print("Etapa 5 - Buscando os andamentos no DataJud...")
    andamentos = buscar_andamentos(virtuais["numero_cnj"].tolist())

    print("Etapa 6 - Analisando as trajetórias e gerando a planilha...")
    resultado = montar_tabela(virtuais, andamentos)
    salvar_planilha(resultado, config.MES)


if __name__ == "__main__":
    main()
