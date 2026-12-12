"""Constantes do projeto: colunas do CSV, institutos canônicos, meses, cores e caminhos."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

ANO = 2026
PERIODO_EXIBIDO = "Jan–Out 2026"  # texto do subtítulo (a coleta segue até o 2º turno)

# Achados de `pesquisas auditar` já conferidos na fonte e confirmados como corretos (não reaparecem no relatório).
# Chave: (AAAA-MM-DD, instituto, tipo do achado).
AUDITORIA_CONFIRMADA: dict[tuple[str, str, str], str] = {
    ("2026-09-27", "BTG/Nexus", "possível inversão"): "Lula 46 / Flávio 44 confirmado (Exame, CNN Brasil, SBT News)",
    ("2026-05-12", "VOX", "possível inversão"): "Lula 40,2 / Flávio 43,8 confere com a Wikipédia",
    ("2026-10-23", "Veritá", "possível duplicata"): "rodadas distintas: campo 18-22/10 e 19-23/10 (pesquisas móveis)",
}

# LIMITAÇÕES CONHECIDAS DOS DADOS (projeto encerrado após o 2º turno, 25/10/2026)
# Pesquisas cujas matérias não divulgaram a rejeição (rej_lula/rej_flavio ficam vazios), e
# observações sobre como algumas linhas foram montadas (ajustes de nulo, fontes únicas etc.).
# (Rejeições já preenchidas em 22/10/2026: PoderData/Aya 5-7, 10-12, 16-18 e 19-21/10; Ipespe 6-8 e
# 13-15/10; Quaest 2-3 e 10-13/10; Indexa 13-14/10; Palver 10-13 e 18-20/10; Datafolha 13-14/10;
# Futura/Apex 14-15 e 19-20/10; MDA/CNT 13-15/10; BTG/Nexus 16-18/10; Meio/Ideia 15-19/10.)
#   - Datafolha, 22-23/09/2026 (BR-00304/2026)
#   - Palver, 20-23/09/2026 (BR-09587/2026) — a rejeição 51/48 divulgada em 29/09 é da rodada 24-27/09
#   - AtlasIntel, 23-28/09/2026 (BR-04391/2026) — instituto raramente publica rejeição
#   - VOX, 26-28/09/2026 (BR-00895/2026)
#   - Futura/Apex, 25-29/09/2026 (BR-01122/2026)
#   - Datafolha, 28/09-01/10/2026 (BR-08039/2026) — data corrigida de 30/09 para 01/10
#     (campo real da pesquisa), confirmado via busca. Uma matéria cita rejeição de 45%/45% "em 1º de
#     outubro" (Datafolha), mas não confirmei se é esta ou a de 29/09-03/10 — reconferir
#   - VOX, 29/09-01/10/2026 (BR-00148/2026)
#   - GERP, 30/09-02/10/2026 (BR-00509/2026) — matéria só trouxe votos válidos (53/47);
#     nulo=7 é estimado (ver cenário de 1º turno da mesma pesquisa), reconferir se publicarem votos totais
#   - Instituto França, 28/09-02/10/2026 (BR-02928/2026)
#   - Datafolha, 29/09-03/10/2026 (BR-01708/2026) — ver nota da Datafolha de 28/09-01/10
#   - AtlasIntel, 27/09-02/10/2026 (BR-00999/2026) — nulo=5,0 estimado a partir dos votos
#     válidos (50,1/49,8); instituto raramente publica rejeição
#   - VOX, 05-07/10/2026
#   - DataTrends, 07-09/10/2026 (BR-03576/2026) — instituto novo, 1ª pesquisa dele
#   - AtlasIntel, 03-08/10/2026 e 13-18/10/2026 (BR-02418/2026) — instituto raramente publica rejeição
#   - DataTrends, 15-17/10/2026 (BR-04454/2026) — nulo=5 (49+46 = 95 nos totais; válidos 51,5/48,5)
#   - Real Time Big Data, 15-19/10/2026 (BR-02952/2026) — nulo=7 (5 + 2)
#   - Instituto França, 16-20/10/2026 (BR-07896/2026) — nulo=19,4 (10,56 branco/nulo + 8,84 NS/NR);
#     instituto reporta muitos indecisos — válidos 50,8/49,2 batem com 40,95/39,65
#   - GERP, 19-21/10/2026 (BR-03835/2026) — fonte somou 99 (50 + 45 + 2 nenhum + 2 NS/NR,
#     arredondamento); nulo ajustado para 5 para fechar 100 (lula/flavio intactos)
#   - Indexa/Broadcast, 20-21/10/2026 (BR-02348/2026) — rejeição não saiu; nulo=10,7 (100 - 44,1 - 45,2)
#   - MDA/CNT, 21-23/10/2026 (BR-02136/2026): rejeição não achada nas matérias; nulo=8,7 (5,8 + 2,9)
#   - Instituto França, 21-23/10/2026 (BR-04863/2026): sem rejeição; nulo=11,3 (100 - 45,6 - 43,1)
#   - Veritá, 18-22/10/2026 (BR-06070/2026): sem rejeição; nulo=2,3 (1,4 + 0,9); instituto novo. As rodadas
#     de 12-16/10 e 15-19/10 (BR-06396/2026) só divulgaram votos válidos (51,1/48,9 e 50,7/49,3), sem
#     totais: entram com nulo=0 (ver "Só votos válidos" abaixo)
# Observações sobre linhas específicas:
#   - Real Time Big Data, 06-07/02/2026 (BR-06428/2026): a pesquisa só testou cenários de 1º turno (Wikipedia,
#     Gazeta do Povo e Blog do Rildo); NÃO teve 2º turno Lula x Flávio, então lula/flavio/nulo ficam vazios de
#     propósito e só a rejeição (48/49) entra. Conferido na auditoria de pesquisas de 2026
#   - Real Time Big Data, 19-23/09/2026: Lula 44 / Flávio 45 (CNN Brasil, Wikipedia); nulo=11 fecha 100; sem rejeição
#   - PoderData/Aya, 06-09/09/2026: Lula 45 / Flávio 47 (manchete do Poder360: "Flávio tem 47% e Lula tem 45%");
#     a linha estava com Lula e Flávio invertidos e foi corrigida
#   - Auditoria de 2026: todas as 95 pesquisas Lula x Flávio da Wikipédia (jan a 10/09) estão no CSV; o CSV tem
#     ainda 8 rodadas do GERP que a Wikipédia não lista (conferidas na Jovem Pan, Exame e Gazeta do Povo)
#   - AtlasIntel, 18-23/10/2026 (BR-06380/2026): sem rejeição; nulo=1,7 (branco/nulo/NS)
#   - Veritá, 19-23/10/2026: sem rejeição; nulo=4,1 (100 - 49,44 - 46,46); válidos 51,56/48,44 batem
#   - Futura, 23-24/10/2026 (BR-09726/2026): totais da Exame (48,2/47,9; branco/nulo 2,3 + indecisos 1,6),
#     fonte única; rejeição Lula 46,2 / Flávio 46,6 (CNN, Exame). nulo=3,9
#   - DataTrends, 19-21/10/2026 (BR-03365/2026): totais 50/46 (Blog do BG, Edmar Lyra) e válidos 51,9/48,1;
#     a lista do Poder360 ainda mostra os 51,5/48,5 da rodada de 15-17/10. Sem rejeição; nulo=4
#   - Palver, 22-24/10/2026 (BR-01794/2026): totais 49/50 (dadobruto.com e portais regionais); nulo=1; sem rejeição
#   - Data Ranking, 14-16/10/2026 (BR-00152/2026): instituto novo e pouco conhecido, com parceria do portal
#     Fonte83; Lula 45,4 / Flávio 44,6 e 4% NS/NR + brancos/nulos (nulo=10). Sem rejeição
#   - Só votos válidos, adicionadas com nulo=0 (a fonte só traz válidos): Veritá 12-16/10 (BR-01107/2026) e 15-19/10
#     (BR-06396/2026), Colectta 23/10 (BR-05601/2026; instituto novo, 3.000 entrevistas) e PoderData/Aya
#     23-24/10 (BR-02828/2026; totais só em imagem). Nelas lula+flavio=100, então a média de nulo cai um pouco
#     e a de Lula/Flávio sobe um pouco; trocar pelos totais reais se aparecerem
#   - AINDA FORA do CSV: Vetor/Arrow 22-23/10 (válidos 52,7/47,3; totais 50/44,9; URA, 6.867 entrevistas):
#     registro no TSE não confirmado (nova busca em dez/2026 também não achou o registro), fora das listas do
#     Poder360 e do Dado Bruto
#   - Real Time Big Data, 19-22/10/2026 (BR-09670/2026): totais 49/45 (nulo=6) conferidos na Transmissão
#     Política; válidos 52/48 (Poder360). Rejeição 36/33 ("não votaria") do Poder360 — nível bem abaixo
#     das outras pesquisas, reconferir a pergunta/metodologia
#   - VOX, 20-22/10/2026 (BR-03259/2026): nulo=10,3 (6,0 nenhum/branco/nulo + 4,3 NS/NR); válidos 50,6/49,4
#     batem; rejeição Lula 44,8 / Flávio 47,1 (Poder360, Bahia Notícias)
#   - Palver, 18-20/10/2026: fonte somou 99 (branco/nulo 1); nulo ajustado para 2 (lula/flavio intactos)
#   - Futura/Apex, 16-17/10/2026 (BR-06715/2026): fonte somou 100,1 (nulo 2,4 + indecisos 1,9); nulo
#     ajustado para 4,2 (lula/flavio intactos)
#   - PoderData/Aya, 16-18/10/2026 (BR-02586/2026): conferido no relatório oficial do PoderData (dez/2026): Flávio 49 /
#     Lula 46 / branco-nulo 4 / NS 2 (soma 101 por arredondamento: nulo=5), rejeição Lula 48 / Flávio 44, margem 1,8
#   - Alfa Inteligência (conferida em dez/2026 na Exame, Folha PE, Gazeta do Povo e Estadão): 15-19/10 (BR-00820/2026,
#     48,8/45,9, rej. 45/46) e 18-22/10 (BR-08496/2026, 49,9/46, rej. 44/45) estão no CSV. Entraram também as
#     pré-1º turno 5-10/06 (BR-03496/2026; nulo 15 = 14 + 1 NS; margem 2,6; Revista Oeste cita campo 7-10/06, o último
#     dia é 10/06 nas duas versões), 23-28/07 (BR-04488/2026; nulo 11 = 10 + 1 NS) e 18-23/09 (BR-02512/2026; nulo 14 =
#     7 + 7 NS). Sem rejeição nas matérias. Também entrou a de 6-11/03 (BR-03165/2026, relatório da própria Alfa:
#     CATI, 1.000 entrevistas, margem 3,1; nulo 21 = nenhum 16 + NS 5; rejeição Lula 49 / Flávio 44)
#   - Palver, 15-20/09/2026: Flávio 47 / Lula 43 / branco-nulo 9 (+ indecisos não informados); nulo=10
#     estimado para fechar 100. Margem 2,8 pp (Revista Oeste e Gazeta do Povo; a Wikipédia diz 3). A rejeição
#     (53/50, CNN, BR-00860/2026) cita campo "15-17/09" — conferir se é a mesma pesquisa
#   - Palver, 4-7/09/2026 (BR-05420/2026): corrigida em dez/2026 de 08/09 para 07/09 (último dia de campo, Exame e
#     Trademap) e de margem ±4 para ±3 (CNN e Trademap)
#   - GERP, 30/09-02/10/2026: uma só pesquisa (Exame, CNN, Gazeta). Em dez/2026 saiu a linha de 03/10 (46/49/5), que
#     duplicava essa e repetia os números da rodada de 24/10; a linha de 02/10 (44/49) é a pesquisa real
#   - Palver, 24-27/09/2026 (BR-02990/2026): Gazeta cita campo até 28/09; CNN e Wikipedia, 27/09 (usado)
#   - Palver, 30/09-03/10/2026: rejeição não encontrada (pendente); nulo=7 (6 branco/nulo + 1 indeciso)
#   - Datafolha, 20-22/10/2026 (BR-09709/2026): nulo=7 (100 - 47 - 46); rejeição 48/48 (Terra/UOL)
CSV_PADRAO = Path("data/pesquisas.csv")
SAIDA_PADRAO = Path("site")
PAGINA_URL = "https://serg0-proxy.github.io/Pesquisas-Eleitorais-2026/"  # GitHub Pages (ativação não verificada)
REPO_URL_PADRAO = "https://github.com/Serg0-Proxy/Pesquisas-Eleitorais-2026"

# ---------------------------------------------------------------------------
# Esquema do CSV (uma linha = uma pesquisa de 2º turno)
# ---------------------------------------------------------------------------
COLUNAS = (
    "data",  # AAAA-MM-DD do ÚLTIMO dia de campo (não a data de publicação)
    "instituto",  # nome canônico (ver INSTITUTOS)
    "lula",  # intenção de voto em Lula (%)
    "flavio",  # intenção de voto em Flávio Bolsonaro (%)
    "nulo",  # brancos, nulos, indecisos e "não sabe" (%)
    "rej_lula",  # rejeição a Lula (%), vazio se a pesquisa não trouxe
    "rej_flavio",  # rejeição a Flávio (%), vazio se a pesquisa não trouxe
    "margem_erro",  # margem de erro, em pontos percentuais
)
COLUNAS_NUMERICAS = COLUNAS[2:]
TOLERANCIA_SOMA = 0.05  # lula + flavio + nulo precisa fechar 100 (± tolerância)

# ---------------------------------------------------------------------------
# Meses
# ---------------------------------------------------------------------------
MESES_CALENDARIO = ("Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez")
MESES_NOME = dict(
    zip(
        MESES_CALENDARIO,
        (
            "Janeiro",
            "Fevereiro",
            "Março",
            "Abril",
            "Maio",
            "Junho",
            "Julho",
            "Agosto",
            "Setembro",
            "Outubro",
            "Novembro",
            "Dezembro",
        ),
        strict=True,
    )
)

# ---------------------------------------------------------------------------
# Períodos dos gráficos de MÉDIA GERAL (intenção e rejeição)
# ---------------------------------------------------------------------------
# Nos gráficos de média e no placar, outubro não usa "Out1/Out2": vira uma divisão por SEMANA
# ("1–4 out" a "19–25 out"), e cada semana termina no domingo (04/10, dia do 1º turno; 11/10; 18/10 e
# 25/10, dia do 2º turno). Ex.: "5–11 out" reúne as pesquisas de 05 a 11/10. Os demais meses seguem
# como mês civil. Cartões, gráficos, placar e tabela usam a mesma divisão.
MES_OUTUBRO = 10

# Resultado oficial do 2º turno (TSE, 100% das seções totalizadas, 25/10/2026), em % dos votos válidos.
# Aparece em uma caixinha, ao lado da dos votos válidos, nos gráficos de intenção, para comparação.
DATA_1_TURNO = date(2026, 10, 4)  # pesquisas de antes dessa data não entram na comparação com o resultado
# Resultado oficial do 2º turno (TSE, 100% das seções; conferido na Agência Brasil). `lula` e `flavio` são % dos
# votos VÁLIDOS; `votos` traz a contagem, de onde sai o resultado em votos TOTAIS (válidos + brancos + nulos).
RESULTADO_FINAL = {
    "data": date(2026, 10, 25),
    "lula": 51.79,
    "flavio": 48.21,
    "votos": {"lula": 64_256_232, "flavio": 59_826_041, "brancos": 1_430_496, "nulos": 2_723_305},
}


def comparecimento() -> int:
    """Votos do 2º turno (válidos + brancos + nulos), a partir de `RESULTADO_FINAL`."""
    return sum(RESULTADO_FINAL["votos"].values())


def resultado_totais() -> dict[str, float]:
    """Resultado oficial em votos totais (% do comparecimento): Lula, Flávio e brancos + nulos."""
    v = RESULTADO_FINAL["votos"]
    comparecimento = sum(v.values())
    return {
        "lula": 100 * v["lula"] / comparecimento,
        "flavio": 100 * v["flavio"] / comparecimento,
        "nulo": 100 * (v["brancos"] + v["nulos"]) / comparecimento,
    }


MAX_DOMINGOS = 5  # outubro de 2026 tem quatro; o quinto só existiria com dias 26–31 (nunca usado)


def domingos_de_outubro(ano: int = ANO) -> tuple[date, ...]:
    """Os domingos de outubro do ano, em ordem (2026: 04, 11, 18 e 25)."""
    d = date(ano, MES_OUTUBRO, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)
    domingos = []
    while d.month == MES_OUTUBRO:
        domingos.append(d)
        d += timedelta(days=7)
    return tuple(domingos)


def periodo_geral(dia: date) -> str:
    """Código do período das médias gerais: mês civil, ou "Dom1".."Dom5" em outubro."""
    if dia.month != MES_OUTUBRO:
        return MESES_CALENDARIO[dia.month - 1]
    domingo = dia + timedelta(days=(6 - dia.weekday()) % 7)  # domingo que encerra a semana
    primeiro = domingos_de_outubro(dia.year)[0]
    return f"Dom{(domingo - primeiro).days // 7 + 1}"


def limites_periodo(codigo: str, ano: int = ANO) -> tuple[date, date]:
    """Primeiro e último dia de um período das médias gerais (mês civil, ou semana de outubro)."""
    if codigo in MESES_CALENDARIO:
        mes = MESES_CALENDARIO.index(codigo) + 1
        proximo = date(ano + (mes == 12), mes % 12 + 1, 1)
        return date(ano, mes, 1), proximo - timedelta(days=1)
    domingo = domingos_de_outubro(ano)[int(codigo.removeprefix("Dom")) - 1]
    return max(domingo - timedelta(days=6), date(ano, MES_OUTUBRO, 1)), domingo


PERIODOS_GERAIS = (
    *MESES_CALENDARIO[:9],
    *(f"Dom{i}" for i in range(1, MAX_DOMINGOS + 1)),
    *MESES_CALENDARIO[10:],
)


def _nome_semana(i: int, domingo: date) -> str:
    inicio = max(domingo - timedelta(days=6), date(domingo.year, MES_OUTUBRO, 1))
    return f"{inicio.day}–{domingo.day} out"


_NOMES_DOMINGO = {f"Dom{i + 1}": _nome_semana(i + 1, d) for i, d in enumerate(domingos_de_outubro())}
# (o 5º domingo, 01/11, cai em novembro e não é usado em 2026)
PERIODOS_GERAIS_NOME = {c: MESES_NOME[c] for c in MESES_CALENDARIO if c != "Out"} | _NOMES_DOMINGO
# Legenda curta dos gráficos de média: "Jan"... "Set", "1–4 out" a "19–25 out", "Nov", "Dez"
PERIODOS_GERAIS_ABREV = {c: c for c in MESES_CALENDARIO if c != "Out"} | _NOMES_DOMINGO

# ---------------------------------------------------------------------------
# Institutos: apenas as formas canônicas são aceitas no CSV
# ---------------------------------------------------------------------------
INSTITUTOS = (
    "Genial/Quaest",
    "Datafolha",
    "Atlas/Intel",
    "Futura/Apex",
    "GERP",
    "BTG/Nexus",
    "Big Data",
    "Meio/Ideia",
    "VOX",
    "PoderData/Aya",
    "MDA/CNT",
    "Paraná Pesquisas",
    "Indexa",
    "Palver",
    "American Analytics Times Brasil/CNBC",
    "Instituto França",
    "Ipespe",
    "DataTrends",
    "Alfa Inteligência",
    "Veritá",
    "Data Ranking",
    "Colectta",
)

# Variações comuns (em minúsculas) aceitas apenas no comando `adicionar`,
# que as converte para a forma canônica antes de gravar no CSV.
ALIASES = {
    "quaest": "Genial/Quaest",
    "poderdata": "PoderData/Aya",
    "nexus": "BTG/Nexus",
    "nexus/btg": "BTG/Nexus",
    "cnt/mda": "MDA/CNT",
    "bigdata": "Big Data",
    "real time big data": "Big Data",
    "atlas": "Atlas/Intel",
    "aatb/cnbc": "American Analytics Times Brasil/CNBC",
    "aatb": "American Analytics Times Brasil/CNBC",
    "american analytics": "American Analytics Times Brasil/CNBC",
    "american analytics times brasil": "American Analytics Times Brasil/CNBC",
    "frança": "Instituto França",
    "franca": "Instituto França",
    "ipespe/abrapel": "Ipespe",
    "datatrends": "DataTrends",
    "alfa": "Alfa Inteligência",
    "alfa inteligencia": "Alfa Inteligência",
    "verita": "Veritá",
    "data ranking": "Data Ranking",
    "dataranking": "Data Ranking",
    "colectta": "Colectta",
    "atlasintel": "Atlas/Intel",
    "futura": "Futura/Apex",
    "ideia": "Meio/Ideia",
    "parana pesquisas": "Paraná Pesquisas",
}

# ---------------------------------------------------------------------------
# Aparência dos gráficos (tons neutros funcionam em tema claro e escuro)
# ---------------------------------------------------------------------------
COR_LULA = "#c8453a"
COR_FLAVIO = "#4a78b8"
COR_NULO = "#8f8878"
COR_TEXTO = "#b8b0a2"
COR_GRADE = "rgba(245, 240, 232, 0.08)"
COR_FUNDO_PONTO = "#141312"  # miolo dos marcadores das linhas (igual ao fundo dos cartões)
# Caixinha de informações ao passar o mouse (e caixinhas dos gráficos): fundo OPACO, quente e escuro,
# com borda fina creme e texto claro.
HOVER_FUNDO = "#26231f"
HOVER_BORDA = "rgba(245, 240, 232, 0.28)"
HOVER_TEXTO = "#f5f0e8"
HOVER_LULA = "#e58b82"  # tons claros de Lula/Flávio para ler bem sobre o fundo da caixinha
HOVER_FLAVIO = "#8fb2e0"
COR_MEDIA = "rgba(217, 169, 40, 0.75)"  # dourado: linha pontilhada da média no gráfico de erro
COR_REGUA = "rgba(245, 240, 232, 0.30)"  # risquinhos entre os períodos, no eixo x
# Placar: um ponto por pesquisa, pintado conforme o resultado (Lula à frente, empate técnico, Flávio à frente)
COR_PLACAR_LULA = "rgba(200, 69, 58, 0.92)"
COR_PLACAR_EMPATE = "rgba(143, 136, 120, 0.85)"
COR_PLACAR_FLAVIO = "rgba(74, 120, 184, 0.92)"
COR_BORDA_BARRA = "rgba(245, 240, 232, 0.30)"  # borda clara fina das barras
COR_CALOR_MEIO = "#1d1b18"  # centro (diferença zero) do mapa de calor
FONTE = "EB Garamond, Georgia, Times New Roman, serif"
FONTE_ROTULO = "Oswald, Arial Narrow, Arial, sans-serif"  # legendas e títulos curtos dos gráficos
