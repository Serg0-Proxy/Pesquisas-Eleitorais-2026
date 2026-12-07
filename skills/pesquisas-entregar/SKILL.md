---
name: pesquisas-entregar
description: Rodar as checagens e entregar o projeto Pesquisas-Eleitorais-2026 (ruff, pytest, validar, build offline, zip, CSV e HTML) e lembrar de atualizar o GitHub.
---

# Checagens e entrega

Use ao fechar qualquer alteração (dados, código ou visual).

## Checagens (tudo precisa passar, nesta ordem)
```bash
ruff check . && ruff format --check .
pytest
pesquisas validar
pesquisas build --offline
```
Se mexeu em `templates/`, `filtros.py`, `analises.py` ou JavaScript, rode também o teste de interface: `npm install jsdom --no-save && node tests/interface/teste_interface.js` (sem linha "FALHA"; os valores esperados valem para o CSV atual).

## Gerar a entrega
`pesquisas empacotar --saida entrega` valida, gera o HTML offline e cria os 3 arquivos: `pesquisas.csv`, `dashboard-python.html` e `pesquisas-eleitorais-2026-python.zip` (sem `.venv`, `site/`, caches, `node_modules`).

## Regras
- **Só substitua os arquivos da pasta de entrega depois** de build e checagens passarem. Nunca encadeie `rm` com um comando que pode falhar.
- O ambiente de trabalho pode ser reiniciado: guarde o trabalho no zip entregue e, ao retomar, reabra a partir dele.
- Atualize `README.md` e `PLANO.md` se algo mudou (contagens, regras, comandos).
- Sem placeholders (`SEU-USUARIO`, `[SEU-NOME]`), sem selos/emojis no README.

## Mensagem final ao dono (curta)
O que mudou, números relevantes, **o que não foi verificado** (ex.: visual em navegador real) e o lembrete: o GitHub é atualizado pelo dono (commit no VS Code). Liste os arquivos entregues.
