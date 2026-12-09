# Retiradas de pauta nas sessões virtuais do STJ

Programa em Python que monta uma tabela dos processos julgados em **sessão virtual**
no STJ em um mês e indica quais deles **saíram de pauta** antes do julgamento
(retirada, adiamento, pedido de vista ou nova inclusão em pauta).

Feito para a disciplina de Ciência de Dados (Mestrado Profissional em Direito,
Regulação e Políticas Públicas – UnB).

## Trabalho final

- **Relatório:** [relatorio/relatorio_trabalho_final.pdf](relatorio/relatorio_trabalho_final.pdf)
  (pergunta, método, resultados, limitações e habilidades da disciplina mobilizadas).
- **Análise:** `analise_resultados.py` lê as planilhas das três rodadas completas
  e gera as tabelas (`relatorio/tabelas.md`) e as figuras (`relatorio/figuras/`).
- **Resultados:** planilhas das rodadas completas em `resultados/`:
  Quarta Turma em mar/2025 e Terceira Turma em jun/2026 e out/2026.

| Rodada | Acórdãos em sessão virtual | Com andamentos no DataJud | Saíram de pauta |
|---|---:|---:|---:|
| 4ª Turma, mar/2025 | 493 | 324 | 18 (5,6%) |
| 3ª Turma, jun/2026 | 5.446 | 3.743 | 33 (0,9%) |
| 3ª Turma, out/2026 | 2.198 | 1.942 | 22 (1,1%) |

Achados principais: a saída de pauta quase nunca aparece no texto do acórdão
(1 menção em 73 processos marcados), só pode ser reconstruída pelos andamentos,
e há retiradas em bloco concentradas em poucos dias e poucos gabinetes.

## Como funciona (6 etapas)

| Etapa | Arquivo | O que faz | Fonte |
|---|---|---|---|
| 1 | `etapa1_espelhos.py` | Baixa os espelhos de acórdãos do mês | Dados Abertos do STJ |
| 2 | `etapa2_virtuais.py` | Fica só com os julgados em "Sessão Virtual de … a …" | texto do campo `decisao` |
| 3 | `etapa3_mencoes.py` | Procura no texto menções a retirada de pauta, vista, adiamento, RtPaut | espelhos |
| 4 | `etapa4_numero_cnj.py` | Descobre o número CNJ de cada processo | íntegras do DJe, atas de distribuição, acervo em tramitação |
| 5 | `etapa5_datajud.py` | Busca os andamentos de cada processo | API pública do DataJud (CNJ) |
| 6 | `etapa6_trajetoria.py` | Analisa os andamentos e grava a planilha | — |

`config.py` guarda as escolhas (mês, órgãos, limite de processos) e `utils.py`
as funções de download (com nova tentativa automática e cache em disco).

## Instalação

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## Uso

1. Abra `config.py` e ajuste:
   - `MES = "2025-03"`
   - `ORGAOS_ESCOLHIDOS = ["quarta-turma"]` (ou vários: `"terceira-turma"`, `"corte-especial"` …)
   - `LIMITE_PROCESSOS = 100` (use `None` para todos)
2. Rode:

```powershell
.venv\Scripts\python main.py
```

3. O resultado fica em `resultados/retiradas_<MES>.xlsx`, com as abas:
   - `sairam_de_pauta`: só os processos marcados;
   - `todos_virtuais`: todos os processos analisados;
   - `resumo`: contagens por órgão julgador.

Para a apresentação em aula, use o notebook `apresentacao.ipynb`, que roda as
etapas uma a uma e mostra as tabelas intermediárias. Ele pode ser aberto no VS Code
ou no Jupyter (`.venv\Scripts\pip install notebook` e depois
`.venv\Scripts\jupyter notebook`).

Os downloads ficam guardados na pasta `dados/`. Rodar de novo é rápido; para
começar do zero, apague essa pasta.

## Regra usada para "saiu de pauta"

O app olha só o **ciclo do recurso julgado na sessão**: os andamentos do DataJud
depois do último julgamento anterior à sessão (coluna `julgamento_anterior`),
limitados aos `JANELA_DIAS` (365) dias antes do fim da sessão virtual.
"Julgamento" é qualquer movimento do ramo 193 da Tabela Processual Unificada do
CNJ (baixada automaticamente em `dados/tpu_movimentos.csv`). Assim a pauta de um
recurso anterior (por exemplo, o AgInt julgado antes dos EDcl) não é contada.

Dentro desse ciclo, o processo é marcado se houve:

- retirada de pauta (códigos TPU 12309 ou 897), **ou**
- adiamento (12106), **ou**
- pedido de vista (12204), **ou**
- inclusões em pauta (417) em dois ou mais dias diferentes. Duas inclusões no
  mesmo dia contam como uma: são recursos do mesmo processo na mesma pauta.

A coluna `certidao_ate_3_dias_da_retirada` mostra se há uma certidão (código 581)
até 3 dias depois da retirada. O texto da certidão não está no DataJud: para lê-lo,
use o link da coluna `link_consulta_stj`.

## Limitações (importante dizer na apresentação)

- **Número CNJ.** Os espelhos trazem só o número de registro do STJ. As atas de
  distribuição começam em 30/06/2023, então processos distribuídos antes só são
  achados se ainda estiverem tramitando. Na Quarta Turma, mais ou menos 1 em cada
  4 processos fica sem número CNJ e sem andamentos.
- **DataJud junta os recursos.** Todos os recursos de um processo no STJ (AgInt,
  EDcl …) ficam no mesmo número CNJ. A regra do ciclo reduz esse problema, mas os
  casos marcados ainda precisam de conferência manual.
- **Inclusão em pauta (417)** não diz se a pauta era virtual ou presencial.
- O espelho só existe para processos **julgados**. Processos retirados e
  ainda não julgados não aparecem.
- Quem pediu o destaque ou a retirada não está nos dados públicos; isso exige
  pedido via Lei de Acesso à Informação.
- **Espelhos repetidos.** O mesmo acórdão pode vir em dois arquivos mensais de
  espelhos. As planilhas de `resultados/` ainda têm essas linhas; o script
  `analise_resultados.py` as remove (registro + classe + data da sessão).

## Fontes

- Espelhos de acórdãos: https://dadosabertos.web.stj.jus.br/dataset/?q=espelhos-de-acordaos
- Íntegras do DJe: https://dadosabertos.web.stj.jus.br/dataset/integras-de-decisoes-terminativas-e-acordaos-do-diario-da-justica
- Atas de distribuição: https://dadosabertos.web.stj.jus.br/dataset/atas-de-distribuicao
- Acervo em tramitação: https://dadosabertos.web.stj.jus.br/dataset/acervo-em-tramitacao
- API pública do DataJud: https://datajud-wiki.cnj.jus.br/api-publica/
- Consulta processual do STJ: https://processo.stj.jus.br/processo/pesquisa/
