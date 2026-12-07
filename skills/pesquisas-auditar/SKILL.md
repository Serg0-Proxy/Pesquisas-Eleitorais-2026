---
name: pesquisas-auditar
description: Auditar o CSV de pesquisas 2026 (Lula x Flávio) em busca de inversões, pesquisas faltando, rejeições ausentes, margens e duplicatas, com os comandos auditar e conferir.
---

# Auditar os dados

Use para checar se o CSV está completo e correto. Exige o projeto (zip) e o ambiente instalado (`pip install -e ".[dev]"`).

## Comandos
- `pesquisas status`: resumo de uma tela (totais, último período, institutos, itens de atenção).
- `pesquisas auditar`: lista **suspeitas**: possível inversão Lula/Flávio, margem atípica (<0,8 ou >3,5), duplicata a 1 dia, lacunas de 21+ dias, rejeição ausente, nulo=0, institutos sem pesquisas.
- `pesquisas conferir FONTE.csv`: compara com uma lista externa (colunas `instituto,data,lula,flavio`). Mostra o que falta no CSV, o que difere, as **inversões** e o que só existe no CSV. Há uma fonte pronta: `data/fontes/wikipedia_2turno_ate_10set.csv` (jan a 10/09/2026; resultado esperado: 0 faltando, 0 diferentes; 8 rodadas do GERP só no CSV, já confirmadas).

## Fluxo
1. `pesquisas status` e `pesquisas auditar`.
2. Para cada item "atenção", **confirme na fonte** (Poder360, Exame, CNN, Gazeta). Auditoria só aponta suspeitas: não corrija sem confirmar.
3. Para um período novo, monte um CSV com a lista de um agregador (`dadobruto.com/2turno`, Wikipédia) e rode `pesquisas conferir`.
4. Corrija com a skill `pesquisas-adicionar` (inversão: troque lula/flavio mantendo o nulo; falta: adicione).
5. Registre achados e correções na seção LIMITAÇÕES do `config.py` e na tabela de histórico do `PLANO.md`.

## Conhecidos (não reabrir sem motivo)
- Inversões já corrigidas: Quaest 02–03/10 e PoderData 06–09/09.
- Big Data 06–07/02 não tem 2º turno (só rejeição 48/49), confirmado.
- Palver 04–07/09: margem ±4 no CSV contra ±3 na Wikipédia (a conferir).
- Vetor/Arrow (22–23/10) fora por registro não confirmado.
- Inversão detectada pela heurística pode ser falso positivo (ex.: Nexus 27/09 e VOX 12/05 são reais).

## Resultado
Entregue um relatório curto: o que foi verificado, divergências confirmadas (com fonte), correções feitas, pendências.
