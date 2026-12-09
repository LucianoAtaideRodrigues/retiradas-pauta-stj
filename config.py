"""
config.py - Configurações do programa.

Altere aqui o mês e o órgão julgador antes de rodar o main.py.
"""
from pathlib import Path

# ---------------------------------------------------------------
# 1) O QUE PESQUISAR
# ---------------------------------------------------------------
MES = "2025-03"                 # mês das sessões virtuais (AAAA-MM)

# Órgão julgador da demonstração. Use um dos nomes da lista ORGAOS abaixo.
# Para rodar todos os órgãos, troque por: ORGAOS_ESCOLHIDOS = list(ORGAOS)
ORGAOS_ESCOLHIDOS = ["quarta-turma"]

# Limite de processos para a demonstração em aula (None = todos).
# Com um limite pequeno o programa baixa menos arquivos e roda em poucos minutos.
LIMITE_PROCESSOS = 100

# Quantos dias antes do fim da sessão olhamos os andamentos
# para procurar retiradas, adiamentos e inclusões em pauta.
JANELA_DIAS = 365

# ---------------------------------------------------------------
# 2) ÓRGÃOS JULGADORES DO STJ (nome usado nos Dados Abertos -> nome por extenso)
# ---------------------------------------------------------------
ORGAOS = {
    "corte-especial": "CORTE ESPECIAL",
    "primeira-secao": "PRIMEIRA SEÇÃO",
    "segunda-secao": "SEGUNDA SEÇÃO",
    "terceira-secao": "TERCEIRA SEÇÃO",
    "primeira-turma": "PRIMEIRA TURMA",
    "segunda-turma": "SEGUNDA TURMA",
    "terceira-turma": "TERCEIRA TURMA",
    "quarta-turma": "QUARTA TURMA",
    "quinta-turma": "QUINTA TURMA",
    "sexta-turma": "SEXTA TURMA",
}

# ---------------------------------------------------------------
# 3) ENDEREÇOS DAS FONTES
# ---------------------------------------------------------------
CKAN_STJ = "https://dadosabertos.web.stj.jus.br/api/3/action/"
PACOTE_ATAS = "atas-de-distribuicao"
PACOTE_INTEGRAS = "integras-de-decisoes-terminativas-e-acordaos-do-diario-da-justica"

DATAJUD_URL = "https://api-publica.datajud.cnj.jus.br/api_publica_stj/_mget"
# Chave pública divulgada pelo CNJ em https://datajud-wiki.cnj.jus.br/api-publica/acesso
DATAJUD_CHAVE = "cDZHYzlZa0JadVREZDJCendQbXY6SkJlTzNjLV9TRENyQk1RdnFKZGRQdw=="

# ---------------------------------------------------------------
# 4) CÓDIGOS DE MOVIMENTO (Tabela Processual Unificada do CNJ)
#    https://www.cnj.jus.br/sgt/consulta_publica_movimentos.php
# ---------------------------------------------------------------
COD_INCLUSAO_PAUTA = {417}
COD_RETIRADA = {12309, 897}     # 12309 "Retirada" (desde nov/2023); 897 "Retirada de pauta" (antigo)
COD_ADIAMENTO = {12106}
COD_VISTA = {12204}
COD_DOCUMENTO = 581             # "Documento" (o complemento diz se é Certidão)

# ---------------------------------------------------------------
# 5) PASTAS
# ---------------------------------------------------------------
PASTA_BASE = Path(__file__).parent
PASTA_DADOS = PASTA_BASE / "dados"          # arquivos baixados (cache)
PASTA_SAIDA = PASTA_BASE / "resultados"     # planilhas geradas
