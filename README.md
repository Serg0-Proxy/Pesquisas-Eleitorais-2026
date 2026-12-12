# Pesquisas Eleitorais 2026 - 2º Turno

Projeto de análise de dados que acompanha as pesquisas de intenção de voto e de rejeição do 2º turno da eleição presidencial de 2026 (Lula x Flávio Bolsonaro). Os dados ficam em um CSV, as médias e os gráficos são calculados em Python (pandas e Plotly) e o resultado é um dashboard em HTML.

Projeto encerrado após o 2º turno (25/10/2026), com dados até 24/10.

Dashboard online: https://serg0-proxy.github.io/Pesquisas-Eleitorais-2026/

## Dados

Um único arquivo, `data/pesquisas.csv`, com uma pesquisa por linha: 205 pesquisas de 22 institutos, de janeiro a outubro de 2026.

| Coluna | Descrição |
|--------|-----------|
| `data` | último dia de campo da pesquisa (não a data de publicação) |
| `instituto` | nome do instituto, sempre na forma canônica definida em `config.py` |
| `lula`, `flavio`, `nulo` | intenção de voto em %; os três somam 100% |
| `rej_lula`, `rej_flavio` | rejeição em %; sempre os dois preenchidos ou os dois vazios |
| `margem_erro` | margem de erro, em pontos percentuais |

Entram só pesquisas nacionais de institutos registrados no TSE. Os dados pertencem aos institutos, e o projeto não tem vínculo com campanhas.

## Estrutura do projeto

```
Pesquisas-Eleitorais-2026/
├── data/
│   ├── pesquisas.csv          # uma pesquisa por linha
│   ├── historico.csv          # pesquisas finais dos 2ºs turnos anteriores (com fonte)
│   ├── historico_eleicoes.csv # resultados oficiais e líder do 1º turno (1989 a 2026)
│   └── fontes/                # listas externas para conferência
├── src/pesquisas_eleitorais/
│   ├── config.py              # institutos, períodos e cores
│   ├── data.py                # leitura e validação do CSV
│   ├── metrics.py             # médias, placar e eixos
│   ├── cartoes.py             # cartões (KPIs) já formatados
│   ├── filtros.py             # resultados pré-calculados para os filtros
│   ├── analises.py            # simulador, mapa de calor, ranking e destaques
│   ├── historico.py           # erro das pesquisas nos 2ºs turnos desde 1989
│   ├── ferramentas.py         # auditoria, conferência, importação e empacotamento
│   ├── charts.py              # gráficos Plotly
│   ├── build.py               # gera o HTML
│   ├── cli.py                 # comandos do terminal
│   └── templates/             # HTML (Jinja2) e CSS
├── tests/                     # testes com pytest e teste de interface (jsdom)
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Tecnologias

- Python 3.10+
- pandas e NumPy
- Plotly
- Jinja2
- pytest e ruff
- Fontes Oswald e EB Garamond (licença SIL OFL, em `src/pesquisas_eleitorais/templates/fontes/`), embutidas no HTML

## Como executar

1. Clone o repositório:

   ```
   git clone https://github.com/Serg0-Proxy/Pesquisas-Eleitorais-2026.git
   cd Pesquisas-Eleitorais-2026
   ```
2. Crie e ative um ambiente virtual:

   ```
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Instale as dependências:

   ```
   pip install -r requirements.txt
   ```
4. Gere o dashboard:

   ```
   pesquisas build --offline
   ```

O arquivo `site/index.html` é criado e pode ser aberto direto no navegador. Com `--offline`, o Plotly.js e as fontes ficam dentro do HTML (cerca de 8 MB), que funciona sem internet.

Outros comandos:

- `pesquisas validar`: confere o CSV (nomes, datas, somas e duplicatas)
- `pesquisas medias`: mostra as médias por período no terminal
- `pesquisas ordenar`: ordena o CSV por data
- `pesquisas adicionar`: inclui uma pesquisa, por exemplo:

  ```
  pesquisas adicionar --data 2026-10-20 --instituto "Genial/Quaest" --lula 44 --flavio 45 --nulo 11 --margem-erro 2 --rej-lula 47 --rej-flavio 52
  ```

Ferramentas de manutenção dos dados:

- `pesquisas status`: resumo dos dados
- `pesquisas auditar`: lista suspeitas (possível inversão Lula/Flávio, margem atípica, duplicata)
- `pesquisas conferir FONTE.csv`: compara o CSV com uma lista externa
- `pesquisas importar NOVAS.csv`: adiciona várias pesquisas de uma vez (`--simular` só mostra)
- `pesquisas empacotar`: cria o CSV, o HTML offline e o zip da entrega (na pasta `entrega/`, que não vai para o Git)

Para rodar os testes:

```
pip install pytest ruff
pytest
ruff check .
```

## Como funciona

- Médias: de cada instituto entra só a pesquisa mais recente do período, para quem publica muito não pesar mais que os outros. Na rejeição, vale a mais recente que tenha rejeição.
- Períodos: os meses seguem o calendário. Outubro é dividido em quatro semanas que terminam no domingo (1–4 out, 5–11 out, 12–18 out e 19–25 out), usadas nos cartões, nos gráficos de média, no placar e na tabela completa, de modo que todos mostram os mesmos números.
- Arredondamento: meio para cima (46,95 vira 47,0), feito com `Decimal`.
- Placar: conta todas as pesquisas do mês, sem a regra de uma por instituto.
- Vantagem: só conta como "à frente" quando a diferença passa da margem de erro da pesquisa; senão é empate técnico.
- Votos válidos: cada candidato sobre a soma dos dois, sem nulo, branco e indecisos.
- Filtros: De, Até e Instituto (Visão geral, Placar e Tabela completa). O Python calcula antes os resultados de todos os institutos e de cada um (`filtros.py`); o navegador só troca o que é exibido e recorta o intervalo De–Até, sem fazer conta. Com um instituto escolhido, os cartões mostram a pesquisa mais recente dele no período e o gráfico traz a média geral em linha pontilhada, para comparar.
- Visão geral: o cartão principal mostra a parcela de cada candidato nos votos válidos, com um marcador no resultado oficial, e os destaques são frases geradas em Python para o período e o instituto escolhidos. Cada gráfico tem o botão "Ver tabela".
- Análises: o simulador "e se?" recalcula a média de 9 maneiras (3 escolhas de institutos × 3 pesos) e mostra o erro de cada uma contra o resultado oficial; o mapa de calor, a variação entre dois períodos à escolha (padrão: setembro até 19–25 out) e o ranking comparam os institutos.
- Tabela completa: o botão "Exportar CSV" baixa só as pesquisas que o filtro atual deixa visíveis.
- Resultado final: os gráficos de intenção trazem, ao lado da caixinha dos votos válidos, o resultado oficial do 2º turno (TSE, 25/10/2026: Lula 51,79% x Flávio 48,21%), para comparar com as pesquisas. O valor fica em `RESULTADO_FINAL`, no `config.py`.
- Erro das pesquisas: compara a última pesquisa de cada instituto feita depois do 1º turno com o resultado oficial, em votos válidos. O erro é a parcela de Lula na pesquisa menos a do resultado, em pontos percentuais (negativo: a pesquisa deu menos votos a Lula que as urnas).
- Histórico: a seção "Erro das pesquisas" também compara o erro das pesquisas finais dos 2ºs turnos de 1989 a 2022 (`data/historico.csv`, com fonte) com o de 2026.
- Limitações: algumas pesquisas não divulgaram a rejeição e ficam com esses campos vazios; as que só trazem votos válidos entram com nulo 0. A lista completa está no começo do `config.py`.
- O HTML só exibe: todos os valores e configurações dos gráficos vêm calculados do Python.
