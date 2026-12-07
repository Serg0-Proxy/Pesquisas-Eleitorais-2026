---
name: pesquisas-adicionar
description: Adicionar ou corrigir pesquisas eleitorais (Lula x Flávio, 2026) no CSV do projeto Pesquisas-Eleitorais-2026, com busca, conferência em fontes, regras do CSV e comandos.
---

# Adicionar ou corrigir pesquisas

Use quando o pedido for incluir, achar, conferir ou corrigir pesquisas em `data/pesquisas.csv`. Se o projeto (zip) não estiver na conversa, peça o zip antes de começar.

## Fluxo (não pule etapas)
1. **Buscar** nesta ordem: Poder360 → Exame, CNN Brasil, Gazeta do Povo, Folha, Terra, Correio Braziliense, Jovem Pan → agregador `dadobruto.com/2turno` e Wikipédia → registro `BR-NNNNN/2026` no TSE (PesqEle). O Poder360 bloqueia leitura direta: use os trechos da busca.
2. **Confirmar** em fonte original, de preferência em duas. Nunca inclua só o que o usuário mandou. Confira a **ordem Lula/Flávio** (já houve duas inversões).
3. **Elegibilidade**: só pesquisa **nacional** de instituto **registrado no TSE**. Nunca estadual, nunca projeção/modelo sem campo. Registro não confirmado = não incluir (anotar).
4. **Instituto novo**: acrescentar a `INSTITUTOS` e `ALIASES` em `src/pesquisas_eleitorais/config.py` antes de adicionar.
5. **Adicionar**: uma pesquisa com `pesquisas adicionar --data AAAA-MM-DD --instituto "Nome" --lula N --flavio N --nulo N --margem-erro N [--rej-lula N --rej-flavio N]`; várias com `pesquisas importar novas.csv --simular` e depois sem `--simular`.
6. Rodar `pesquisas validar` e anotar exceções na seção LIMITAÇÕES do `config.py`.
7. Entregar com a skill `pesquisas-entregar`.

## Regras do CSV
- `data` = **último dia de campo**, nunca a publicação.
- `lula + flavio + nulo` fecha 100 (tolerância 0,05). Se a fonte não fecha, ajuste **só o `nulo`**; nunca mexa em `lula`/`flavio`.
- Fonte só com votos válidos: `nulo = 0`.
- Sem 2º turno Lula x Flávio mas com rejeição: `lula/flavio/nulo` vazios.
- Rejeição: os **dois** números ou os **dois** vazios; sem os dois, deixe vazio e anote nas LIMITAÇÕES.
- `nulo` = brancos + nulos + indecisos + não sabe (resíduo que fecha 100).
- Mesma `data` + `instituto` não pode repetir.

## Ao terminar
Informe o que entrou (tabela curta), o que foi ajustado (nulo, fonte única), o que ficou fora e por quê, e o que não foi verificado.
