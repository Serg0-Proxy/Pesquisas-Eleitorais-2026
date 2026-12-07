---
name: pesquisas-dashboard
description: Alterar código, visual ou interface do dashboard de pesquisas 2026 respeitando cálculo só em Python, cores vermelho e azul, filtros pré-calculados e testes.
---

# Alterar o dashboard

Use para mudar gráficos, páginas, filtros, estilo, CLI ou métricas. Exige o projeto (zip).

## Princípios
- **Todo cálculo e todo gráfico em Python.** O JS só alterna, recorta e monta DOM com `textContent`. Nada de `innerHTML` com dados, nada de `localStorage`.
- Cálculo novo = função pura em `metrics.py` ou `analises.py` **com teste** em `tests/`.
- Filtros (De, Até, Instituto): o Python pré-calcula "todos" e cada instituto (`filtros.py`) e vai no JSON `dados-filtros`. **Sem seleção múltipla de institutos.**
- Médias: uma pesquisa por instituto por período; na rejeição, a última **com rejeição**; arredondamento meio para cima; média **simples** (sem ponderação, decisão do dono).
- Períodos: meses civis e outubro em 4 semanas (Out 1 a Out 4) via `config.periodo_geral`. Cartões, médias, placar e tabela usam a mesma divisão.

## Visual
- Vermelho `#ef4444` = Lula, azul `#3b82f6` = Flávio, **só isso**. Interface neutra (ativo = branco). Tema escuro único.
- Caixas de hover/legenda opacas (`HOVER_FUNDO`); linha-guia violeta fraca, 0,8 px, **sem animação** (o Plotly a recria a cada movimento e piscava).
- Constantes visuais em `config.py` (`COR_*`, `HOVER_*`).
- Removidos de propósito (não recriar sem pedido): painel Evolução, aba Por instituto, tema claro, divisão Out1/Out2.

## Padrões
Python 3.10+, `ruff` (linha 120), docstrings e comentários curtos em português, sem código morto (rode uma busca por nomes sem uso após remover algo). README no padrão dos outros repositórios do dono; sem placeholders.

## Teste
`ruff`, `pytest`, `pesquisas validar`, `pesquisas build --offline` e o teste jsdom (`tests/interface/teste_interface.js`). O ambiente do agente não tem Chromium: **declare que o visual não foi visto num navegador**.

## Fechamento
Use a skill `pesquisas-entregar`.
