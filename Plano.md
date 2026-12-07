# PLANO — Pesquisas Eleitorais 2026 (2º turno)

Documento de continuidade. Contém tudo o que um agente precisa para operar, auditar, corrigir e evoluir o projeto sem contexto prévio. Quando este documento e o código divergirem, o código vence; corrija o documento no mesmo commit.

---

## 1. Resumo

| Item | Valor |
|---|---|
| O que é | Dashboard estático (HTML) com as pesquisas do 2º turno presidencial de 2026, **Lula × Flávio Bolsonaro** |
| Dono | Sergio (GitHub `Serg0-Proxy`), projeto de portfólio |
| Repositório | `https://github.com/Serg0-Proxy/Pesquisas-Eleitorais-2026` |
| Página (GitHub Pages) | `https://serg0-proxy.github.io/Pesquisas-Eleitorais-2026/` (ativação não confirmada) |
| Stack | Python 3.10+, pandas, numpy, plotly, jinja2, pytest, ruff |
| Princípio central | **Todo cálculo e todo gráfico são feitos em Python.** O HTML/JS só exibe, alterna e recorta |
| Status | **Encerrado** após o 2º turno (25/10/2026). Dados até 24/10/2026. Só mexer para corrigir dados, melhorar ou manter |
| Datas-chave | 1º turno: 04/10/2026 · 2º turno: 25/10/2026 |
| Resultado oficial (TSE, 100% das seções) | **Lula 51,79%** (64.256.232) × **Flávio 48,21%** (59.826.041), votos válidos |
| Dados | 202 pesquisas, 22 institutos, de 11/01 a 24/10/2026 (`data/pesquisas.csv`) |
| Entregáveis de cada rodada | `pesquisas.csv`, `dashboard-python.html` (gerado com `--offline`), `pesquisas-eleitorais-2026-python.zip` |

---

## 2. Ambiente e comandos

```bash
python3 -m venv .venv && source .venv/bin/activate     # Windows: python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"                                # ou: pip install -r requirements.txt
```

| Comando | Função |
|---|---|
| `pesquisas adicionar --data AAAA-MM-DD --instituto "Nome" --lula N --flavio N --nulo N --margem-erro N [--rej-lula N --rej-flavio N]` | Insere pesquisa, valida tudo e grava na posição cronológica. Se algo falhar, **não grava nada** |
| `pesquisas validar` | Confere o CSV (nomes, datas, somas, duplicatas, rejeição) |
| `pesquisas ordenar` | Ordena o CSV por data |
| `pesquisas medias` | Médias por período no terminal (mesmos números do dashboard) |
| `pesquisas build [--offline] [--saida PASTA] [--repo-url URL]` | Gera `site/index.html`, `site/data/pesquisas.csv`, `site/data/medias_periodos.csv`. `--offline` embute o Plotly.js (arquivo único, ~6,8 MB) |
| `pesquisas status` | Resumo de uma tela: totais, último período, institutos e itens de atenção |
| `pesquisas auditar` | Lista **suspeitas** nos dados (possível inversão Lula/Flávio, margem atípica, duplicata a 1 dia, lacuna de 21+ dias, rejeição ausente, nulo=0). Confirmar na fonte antes de corrigir |
| `pesquisas conferir FONTE.csv [--dias N --tolerancia X]` | Compara o CSV com uma lista externa (`instituto,data,lula,flavio`): faltando, diferentes, **inversões** e só-no-CSV |
| `pesquisas importar NOVAS.csv [--simular]` | Adiciona várias pesquisas de uma vez (apelidos de instituto aceitos). Valida o conjunto; se algo falhar, não grava nada |
| `pesquisas empacotar [--saida PASTA]` | Valida, gera o HTML offline e cria os 3 arquivos de entrega (CSV, HTML, zip sem lixo) |
| `pesquisas --csv OUTRO.csv <comando>` | Usa outro arquivo de dados |

### Checagens obrigatórias antes de entregar (nesta ordem; tudo deve passar)

```bash
ruff check . && ruff format --check .
pytest                                  # 54 testes
pesquisas validar
pesquisas build --offline
# interface (opcional, recomendado se mexeu em template/JS/filtros):
npm install jsdom --no-save && node tests/interface/teste_interface.js   # 49 verificações, sem "FALHA"
```

CI (`.github/workflows/ci.yml`, Python 3.10 e 3.12): `ruff check`, `ruff format --check`, `pytest`, `pesquisas validar`, `pesquisas build --offline`. Deploy (`deploy.yml`): `validar` + `build --repo-url` e publica `site/` no GitHub Pages a cada push em `main`.

---

## 3. Arquitetura

```
Pesquisas-Eleitorais-2026/
├── data/pesquisas.csv                 # FONTE DA VERDADE: uma pesquisa por linha
├── data/fontes/                       # listas externas para conferência (Wikipédia, jan–10/09/2026)
├── skills/                            # 4 skills do Claude (ver §13) + README
├── src/pesquisas_eleitorais/
│   ├── config.py      # institutos canônicos, aliases, períodos, resultado oficial, cores, LIMITAÇÕES dos dados
│   ├── data.py        # ler_csv, validar, preparar (colunas ord/periodo/dia_do_ano), carregar, salvar, adicionar
│   ├── metrics.py     # médias, placar, classificar (empate técnico), eixos, erro vs resultado, LEMBRETE da regra da média
│   ├── charts.py      # gráficos Plotly (intenção, rejeição, placar de caixinhas, erro) e _layout/hover/linha-guia
│   ├── cartoes.py     # cartões (KPIs) já formatados + variações
│   ├── filtros.py     # variantes PRÉ-CALCULADAS (todos + cada instituto): figuras, cartões, destaques, tabelas
│   ├── analises.py    # simulador "e se?", mapa de calor, "quem mais mudou", ranking, cartão principal, destaques
│   ├── ferramentas.py # auditar, conferir, importar, status, empacotar (manutenção dos dados)
│   ├── build.py       # orquestra tudo e renderiza o template; CSV embutido em data URI
│   ├── cli.py         # comandos do terminal
│   └── templates/     # index.html.j2 (HTML + JS mínimo) e estilo.css
├── tests/             # pytest (test_data.py, test_metrics.py, test_ferramentas.py, conftest.py) + interface/teste_interface.js (jsdom)
├── .github/workflows/ # ci.yml, deploy.yml
├── .vscode/           # extensions.json, settings.json (interpretador do Windows)
├── README.md · PLANO.md · LICENSE (MIT) · pyproject.toml · requirements.txt · .gitignore
```

**Fluxo:** `CSV → data.carregar (valida + deriva colunas) → metrics/analises/filtros (cálculos) → charts (figuras Plotly) → build (Jinja2 + JSON embutido) → site/index.html`.

**Filtros (De, Até, Instituto):** `filtros.construir_filtros` gera, para "todos" (chave `""`) e para cada instituto, o pacote completo (`fig_intencao`, `fig_rejeicao`, `fig_placar_*`, `kpis` por período, `hero`, `destaques`, `placar`, `tabela_*`). Vai em `<script type="application/json" id="dados-filtros">` (≈1,4 MB). O JS só escolhe a variante, recorta o intervalo De–Até (`xaxis.range`/`yaxis.range`) e chama `Plotly.react`. **Seleção de vários institutos é inviável por design** (2²² combinações): só "todos" ou um.

---

## 4. Dados (`data/pesquisas.csv`)

Colunas, nesta ordem: `data,instituto,lula,flavio,nulo,rej_lula,rej_flavio,margem_erro`. Decimal com ponto. Ordenado por data.

| Campo | Regra |
|---|---|
| `data` | **Último dia de campo**, nunca a data de publicação. `AAAA-MM-DD`, ano 2026 |
| `instituto` | Forma canônica de `config.INSTITUTOS` (22). Variações entram em `ALIASES` (ex.: `real time big data` → `Big Data`, `nexus` → `BTG/Nexus`) |
| `lula`, `flavio`, `nulo` | % em votos **totais**. `lula + flavio + nulo` fecha 100 (tolerância 0,05). Todos preenchidos ou todos vazios |
| `nulo` | Brancos + nulos + indecisos + não sabe (+ "nenhum"). É o **resíduo** que fecha 100 |
| `rej_lula`, `rej_flavio` | Rejeição ("não votaria de jeito nenhum"). **Os dois preenchidos ou os dois vazios**, nunca um só |
| `margem_erro` | Pontos percentuais, > 0 |
| Duplicata | Mesma `data` + `instituto` é erro |

**Casos especiais já decididos**
- Fonte só traz **votos válidos** → `nulo = 0` (Veritá 12–16/10 e 15–19/10, Colectta, PoderData 23–24/10).
- Soma da fonte ≠ 100 (arredondamento, ex.: 99 ou 100,1) → ajustar **só o `nulo`**. **Nunca** mexer em `lula`/`flavio` para fechar a soma.
- Pesquisa **sem** 2º turno Lula×Flávio mas com rejeição → linha só com `rej_*` (Big Data 07/02: `lula/flavio/nulo` vazios, rej 48/49). Confirmado em Wikipédia, Gazeta do Povo e Blog do Rildo.
- Rejeição não divulgada ou só um dos dois números → deixar **os dois** vazios e anotar na seção "LIMITAÇÕES" de `config.py`.

---

## 5. Protocolo para adicionar ou corrigir uma pesquisa (não pular etapas)

1. **Buscar** nesta ordem: Poder360 → outros portais (Exame, CNN Brasil, Gazeta do Povo, Folha, Terra, Correio Braziliense, Jovem Pan, Money Times, SBT News) → agregadores → TSE (PesqEle) para o registro `BR-NNNNN/2026`.
2. **Nunca adicionar só o que o usuário mandou**: confirmar em fonte original e, quando possível, em duas fontes. Conferir também a **ordem Lula/Flávio** (já houve duas inversões, ver §10).
3. Elegibilidade: **somente pesquisas nacionais** de institutos **registrados no TSE**. Nunca estaduais, nunca projeções/modelos sem pesquisa de campo. Registro não confirmado → **não incluir** e anotar (caso Vetor/Arrow, ver §9).
4. Instituto novo → incluir em `INSTITUTOS` **e** em `ALIASES` (`config.py`) **antes** de `adicionar`.
5. `pesquisas adicionar ...` (preencher `--rej-*` só se achar os dois). Para várias de uma vez: `pesquisas importar novas.csv --simular` e depois sem `--simular`.
6. Rodar `pesquisas ordenar` (se editou o CSV à mão) e `pesquisas validar`.
7. Anotar em `config.py` (seção LIMITAÇÕES): rejeição ausente, ajuste de `nulo`, fonte única, discrepância de datas, registro BR.
8. Checagens obrigatórias (§2) → regenerar os 3 entregáveis.

**Fontes úteis:** `dadobruto.com/2turno` (todas as pesquisas de 5 a 24/10 com totais e registro); Wikipédia (en) "Opinion polling for the 2026 Brazilian presidential election" (tabela Lula × Flávio completa de jan a 10/09); páginas do Poder360 ("Saiba como estão Lula e Flávio nas últimas N pesquisas"). O site do Poder360 bloqueia leitura direta (bot detection): usar o trecho dos resultados de busca. Totais do PoderData saem só em imagem (usar Gazeta do Povo, CNN ou agregadores).

---

## 6. Metodologia (regras que não podem ser quebradas)

| Tema | Regra |
|---|---|
| **Períodos** | Mês civil; **outubro em 4 semanas terminadas no domingo**: Out 1 (01–04/10), Out 2 (05–11), Out 3 (12–18), Out 4 (19–25). Código interno `Dom1..Dom4`. Função `config.periodo_geral`. Vale para cartões, médias, placar e tabela |
| **Média** | Por período, de cada instituto entra **só a pesquisa mais recente**. Média simples (decisão do dono; **sem ponderação**), arredondamento **meio para cima** com `Decimal` (46,95 → 47,0) |
| **Intenção vs rejeição** | A "mais recente" é escolhida **por métrica**: na intenção, a última do instituto no período; na rejeição, a **última que tenha rejeição**, mesmo que não seja a mesma pesquisa |
| **Placar / empate técnico** | Conta **todas** as pesquisas do período (sem a regra de uma por instituto). `classificar`: empate se `|a − b| ≤ margem_erro` da própria pesquisa |
| **Votos válidos** | `Lula ÷ (Lula + Flávio)`, sem nulo/NS |
| **Erro das pesquisas** | Última pesquisa de cada instituto **após o 1º turno** (data > 04/10 e ≤ 25/10): `válidos_lula − 51,79`, em p.p. (negativo = deu menos votos a Lula). Média −2,6 p.p.; os 20 institutos subestimaram Lula; mais perto: VOX (−1,2); mais longe: Big Data (−3,9) |
| **Cartões (KPIs)** | Último período com dado até "Até"; variação "vs. período anterior" (o anterior **com dado**) |
| **Simulador** | 9 cenários por período: institutos {todos; só margem ≤ 2 p.p.; só quem divulgou rejeição} × peso {simples; 1/margem; 1/margem²}. `todos + simples` **tem que ser idêntico** à média do dashboard (há teste) |
| **Mapa de calor** | Períodos Set e Out 1–4; célula = (válidos Flávio − válidos Lula) da última pesquisa do instituto |
| **Quem mais mudou** | Variação dos válidos de Flávio entre Out 1 e Out 4, só institutos com pesquisa nos dois |

Estado de referência (Out 4): intenção Lula 46,5 / Flávio 48,1 / nulo 5,4 (19 institutos); válidos Lula 49,2 × Flávio 50,8; rejeição Lula 46,1 / Flávio 45,2 (12 institutos).

---

## 7. Dashboard (o que existe)

Menu lateral (ícones), tema **escuro único**. Páginas:

| Página | Conteúdo |
|---|---|
| **Visão geral** | Abas Intenção/Rejeição · cartão principal (válidos + marcador do resultado oficial) · 3 cartões · destaques em texto · gráfico por período · "Ver tabela" |
| **Placar** | Abas Intenção/Rejeição · "Por período" (3 cartões) e "Todos os períodos" (uma caixinha por pesquisa: vermelho Lula, cinza empate, azul Flávio) |
| **Análises** | Simulador "e se?" · mapa de calor · quem mais mudou · ranking (5 mais favoráveis a cada lado) |
| **Erro das pesquisas** | Cartões + barras por instituto + "Ver tabela" |
| **Tabela completa** | Uma tabela por período, linha de média, "Exportar CSV (filtro atual)", links para baixar CSV e médias |

Barra de filtros (**De, Até, Instituto, Limpar**) em Visão geral, Placar e Tabela completa, com etiquetas dos filtros ativos. Com instituto escolhido: cartões sem a palavra "média", e o gráfico traz a média geral em linha pontilhada. Botões "Baixar CSV" (data URI, funciona com o HTML aberto sozinho) e "Código no GitHub" (nova aba). Endereço guarda a página (`#erro`).

**Removidos de propósito (não recriar sem pedido):** painel "Evolução das pesquisas"; aba "Por instituto"; tema claro; divisão Out1/Out2; ponderação na média.
**Fora de escopo:** seleção múltipla de institutos; filtros de rede/UF/categoria; plano de ação (vindos do vídeo-referência, não se aplicam).

---

## 8. Padrões

**Código:** Python 3.10+, `ruff` com `line-length = 120`, regras `E,F,I,B,UP,SIM`; docstrings e comentários em português, curtos; nomes em português sem acento; sem código morto (conferir nomes sem uso após remover funcionalidade); `from __future__ import annotations`. Cálculo novo → função pura em `metrics.py`/`analises.py` **com teste**.

**HTML/JS:** JS mínimo e só de exibição (alternar, recortar, montar DOM com `textContent`, nunca `innerHTML` com dados). Nada de `localStorage`. Dados vão no JSON embutido. Gráficos Plotly com fundo transparente.

**Visual:** vermelho (`#ef4444`) = Lula e azul (`#3b82f6`) = Flávio, **sempre e só isso**; interface em tons neutros (ativo = círculo/pílula branca). Cartões arredondados, sombra suave, gradiente nos cartões de candidato. Caixas do hover e da legenda: fundo opaco `#2b3a52`. Linha-guia do hover: violeta fraca (`rgba(167,139,250,.38)`), 0,8 px, estática, presa aos pontos (**sem animação CSS**: o Plotly recria a linha a cada movimento e a animação piscava). Constantes visuais ficam em `config.py` (`COR_*`, `HOVER_*`).

**Texto/escrita (igual aos outros repositórios do dono):** PT-BR, direto, sem enrolação; README com seções Dados, Estrutura do projeto, Tecnologias, Como executar (passos numerados, ativação `.\.venv\Scripts\Activate.ps1`), Como funciona; **sem selos, sem emojis, sem "placeholders"** (`[SEU-NOME]`, `SEU-USUARIO`, comentários-modelo). Números no dashboard com ponto decimal; no README, com vírgula.

**Dados:** nunca editar o CSV sem rodar `validar`; nunca "arredondar para fechar" mexendo em `lula`/`flavio`.

---

## 9. Limitações e decisões em aberto

- Rejeição ausente (campos vazios): lista completa na seção LIMITAÇÕES de `config.py` (ex.: Atlas, VOX 05–07/10, DataTrends, França, Big Data 15–19/10, GERP 19–21/10, Datafolha 22–23/09 e 28/09–03/10, Futura 25–29/09).
- Datafolha 28/09–01/10 e 29/09–03/10: uma matéria cita rejeição 45/45 em "1º de outubro", mas não foi possível ligar a nenhuma das duas rodadas.
- **Vetor/Arrow** (22–23/10; válidos 52,7/47,3; totais 50/44,9): **fora** por registro no TSE não confirmado e ausência nas listas do Poder360 e do Dado Bruto.
- PoderData 16–18/10: totais 49/46 vieram de agregador secundário; reconferir no Poder360.
- Futura 19–20/10 e 23–24/10 e Palver 22–24/10: totais de fonte única/agregador (anotado).
- Data Ranking (BR-00152/2026): instituto pouco conhecido; entra, mas é ponto fora da curva (Lula à frente).
- Palver 04–07/09: margem ±4 no CSV contra ±3 na Wikipédia (conferir).
- Palver 15–20/09: margem (3 p.p.) vem da Wikipédia; rejeição 53/50 cita campo "15–17/09".
- **Não verificado em navegador real** pelo agente (sem Chromium no ambiente): visual da etapa 1 foi aprovado pelo dono; etapas 2 e 3 só passaram nos testes jsdom e pytest. Abrir o HTML e olhar antes de publicar.
- README sem captura de tela (a antiga foi removida por desatualizada). Para incluir: salvar `docs/dashboard.png` e só então adicionar `![Dashboard](docs/dashboard.png)`.
- GitHub Pages: link do README não confirmado como ativo.

---

## 10. Histórico de decisões e lições

| Quando | Fato / decisão |
|---|---|
| Regra 3 do protocolo | Soma ≠ 100 → ajustar só `nulo` |
| Rejeição por métrica | Média de rejeição usa a última pesquisa **com rejeição** de cada instituto (corrigiu um artefato: só 2 institutos entravam e Flávio parecia mais rejeitado) |
| Pesos | Dono decidiu **manter média simples**. Teste em Out 4: simples 50,89% × ponderada 50,92–50,97% (Flávio, válidos); real 48,21%. Nenhuma versão chega perto |
| **Inversões Lula/Flávio no CSV original** | Quaest 02–03/10 (estava 44/42, correto Lula 42 / Flávio 44) e PoderData 06–09/09 (estava 47/45, correto Lula 45 / Flávio 47). Sempre conferir a ordem na fonte |
| Auditoria 2026 | Wikipédia (95 pesquisas Lula×Flávio de jan a 10/09): **0 faltando** no CSV. Adicionada Big Data 19–23/09 (44/45/11). O CSV tem 8 rodadas do GERP que a Wikipédia não lista (confirmadas em Jovem Pan, Exame, Gazeta) |
| Menus | Removidos "Evolução" e "Por instituto" a pedido |
| Ferramentas e skills | Criados `status`, `auditar`, `conferir`, `importar`, `empacotar` (módulo `ferramentas.py`, 7 testes), `data/fontes/` e 4 skills (`skills/`) |
| Etapas do redesenho | 1 visual+menu → 2 filtros → 3 novas funções (todas concluídas) |
| Atenção operacional | O ambiente de trabalho do agente pode ser **reiniciado**: reabrir o projeto a partir do último zip entregue. **Só substituir os arquivos de entrega depois que build e checagens passarem** (uma vez o zip foi apagado por um `rm` encadeado a um comando que falhou) |

---

## 11. Entrega e fluxo de trabalho

1. Trabalhar em cópia limpa do projeto (último zip entregue).
2. Rodar as checagens (§2). Só então copiar para a pasta de entrega: `pesquisas.csv`, `dashboard-python.html` (build `--offline`), zip do projeto **sem** `.venv`, `site/`, caches, `*.egg-info`.
3. Informar ao dono: o que mudou, números relevantes, o que **não** foi verificado, e pedir confirmação só quando houver decisão real.
4. **Atualizar o GitHub é feito pelo dono** (commit local no VS Code); o agente não tem acesso e deve dizer isso.

**Comunicação com o dono:** responder só ao que foi pedido, em PT-BR, conciso e direto; sem informação extra, exceto o que for realmente importante para o contexto (ex.: um dado atípico que muda a leitura). Declarar sempre o que não foi testado. Em tarefa grande, trabalhar em etapas e confirmar a etapa anterior.

---

## 12. Tarefas delegáveis (com critério de aceite)

| # | Tarefa | Critério de aceite |
|---|---|---|
| T1 | Adicionar/corrigir pesquisa | Protocolo do §5 cumprido; `validar` ok; nota em LIMITAÇÕES; checagens ok; 3 entregáveis |
| T2 | Preencher rejeições ausentes | Os **dois** números de cada pesquisa, em duas fontes ou fonte primária; item removido da lista de LIMITAÇÕES |
| T3 | Auditar inversões Lula/Flávio | `pesquisas auditar` + `pesquisas conferir` contra fonte (agregador/Wikipédia/Poder360); relatório das divergências; correção só com a ordem confirmada |
| T4 | Auditar 11/09–25/10 por instituto | Montar CSV de fonte (agregador) e rodar `pesquisas conferir`; nenhuma pesquisa nacional registrada faltando |
| T5 | Confirmar registro TSE (PesqEle) | Lista `BR-NNNNN/2026` por pesquisa; decidir Vetor/Arrow e Data Ranking |
| T6 | Captura de tela no README | `docs/dashboard.png` criado **antes** da linha no README |
| T7 | Conferência visual em navegador | Percorrer 5 páginas, filtros, "Ver tabela", exportar CSV, tela estreita (<860 px: menu vai para a base; caixinhas de válidos/resultado podem encostar) |
| T8 | Integrar o teste jsdom ao CI | Job com Node e `npm install jsdom --no-save`; valores esperados atualizados se o CSV mudar |
| T9 | Refinos de interface | Sem quebrar §6, §7 e §8; testes e jsdom ok |

**Definition of Done (qualquer tarefa):** `ruff check`, `ruff format --check`, `pytest`, `pesquisas validar`, `pesquisas build --offline` passando; sem placeholders; README e este PLANO atualizados se algo mudou; resumo curto ao dono com o que ficou sem verificar.

---

## 13. Skills

Pasta `skills/` (cada uma com `SKILL.md`, validadas com o validador oficial). Instalação e plano B: `skills/README.md`.

| Skill | Cobre |
|---|---|
| `pesquisas-adicionar` | §4 e §5: busca, confirmação, regras do CSV, comandos `adicionar`/`importar` |
| `pesquisas-auditar` | `status`, `auditar`, `conferir`, casos já resolvidos e falsos positivos conhecidos |
| `pesquisas-dashboard` | §6, §7 e §8: princípios de código, visual, testes |
| `pesquisas-entregar` | §2 e §11: checagens, `empacotar`, regras de entrega e mensagem final |

Mudou uma regra neste documento → atualizar a skill correspondente no mesmo commit.

---

## 14. Como operar no Claude gratuito

Fatos conferidos na central de ajuda da Anthropic (podem mudar; reconferir se algo não aparecer na sua conta):
- O plano gratuito tem **Projetos** (até 5). Sem busca no conhecimento (RAG): tudo o que está no conhecimento do projeto ocupa a janela de contexto de **cada chat**.
- Os chats de um projeto **não enxergam uns aos outros**: compartilham só as instruções e o conhecimento do projeto.
- O uso é limitado por mensagens e pelo tamanho do chat: chat longo gasta mais por mensagem.
- Skills: a central de ajuda lista o plano gratuito (Customize > Skills, com "Code execution and file creation" ligado), mas a documentação da plataforma cita o envio de skills personalizadas só para planos pagos. **Teste na sua conta**; se não houver o botão de envio, use o plano B abaixo.

**Estrutura recomendada**
1. **Um único projeto** ("Pesquisas Eleitorais 2026"). Os outros 4 espaços ficam livres.
2. **Conhecimento do projeto (pequeno):** `PLANO.md` (~20 KB) e `pesquisas.csv` (~8 KB). **Não** colocar o HTML (~6,8 MB) nem o zip. Plano B das skills: acrescentar os 4 `SKILL.md` (~10 KB).
3. **Instruções do projeto (curtas):**
   ```
   Projeto Pesquisas-Eleitorais-2026. Leia o PLANO.md antes de agir e siga suas regras.
   Responda em português, direto, só o que foi pedido; declare o que não foi verificado.
   Dados: nunca incluir pesquisa sem confirmar em fonte original; data = último dia de campo; soma 100 ajustando só o nulo.
   Todo cálculo em Python; vermelho = Lula, azul = Flávio.
   Antes de entregar: ruff, pytest, pesquisas validar, pesquisas build --offline. Entregar CSV, HTML offline e zip.
   Ao fim de cada tarefa, atualizar a tabela de histórico do PLANO.md.
   ```
4. **Um chat por tipo de tarefa, curto, e um chat novo a cada tarefa:**

   | Chat | Anexar | Skill | Resultado |
   |---|---|---|---|
   | Dados — adicionar pesquisas | zip do projeto | `pesquisas-adicionar` | CSV + zip atualizados |
   | Auditoria | zip + lista de fonte | `pesquisas-auditar` | relatório + correções |
   | Código/Interface | zip | `pesquisas-dashboard` | zip + HTML |
   | Entrega | zip | `pesquisas-entregar` | 3 arquivos |

5. **Passagem de bastão:** como os chats não se enxergam, termine cada chat pedindo "atualize o histórico do PLANO.md e entregue o zip" e abra o próximo anexando **o zip mais recente**. O zip é a memória do projeto.
6. **Para gastar menos:** peça tudo numa mensagem só; use `pesquisas importar` para várias pesquisas; use `pesquisas status` e `pesquisas auditar` em vez de pedir buscas amplas; feche o chat ao terminar (chats longos, como o que originou este projeto, consomem o limite rápido).
