from __future__ import annotations

import math

import pandas as pd
import pytest

from pesquisas_eleitorais.metrics import (
    classificar,
    eixo_intencao,
    eixo_simples,
    media_meio_para_cima,
    medias_periodos,
    placar,
    placar_periodos,
)


# ---------------------------------------------------------------------------
# Arredondamento "meio para cima"
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("valores", "esperado"),
    [
        ([46.95], 47.0),  # o caso citado no enunciado do projeto
        ([46.94], 46.9),
        ([44.95], 45.0),  # round() nativo do Python arredondaria para 44.9 (par mais próximo)
        ([2.675], 2.7),  # 2.675 não é exatamente representável em float binário
        ([10, 20], 15.0),
        ([], math.nan),
        ([10, None, float("nan"), 20], 15.0),  # ignora ausentes
    ],
)
def test_media_meio_para_cima(valores: list[float], esperado: float) -> None:
    resultado = media_meio_para_cima(valores)
    if math.isnan(esperado):
        assert math.isnan(resultado)
    else:
        assert resultado == esperado


def test_medias_periodos_do_exemplo(df_exemplo: pd.DataFrame) -> None:
    med = medias_periodos(df_exemplo).set_index("mes")
    # Janeiro: Genial/Quaest aparece duas vezes (11/01 e 20/01) -> a média usa só a
    # mais recente (20/01: 46), não a média das duas
    assert med.loc["Jan", "lula"] == 46.0
    assert med.loc["Jan", "n_intencao"] == 1
    # n (total bruto de pesquisas do mês, sem deduplicar) continua contando as duas
    assert med.loc["Jan", "n"] == 2
    # Fevereiro: Datafolha não traz rejeição -> média usa só Atlas/Intel
    assert med.loc["Fev", "n_rejeicao"] == 1
    assert med.loc["Fev", "rej_lula"] == 48.0


def test_medias_periodos_usa_so_a_ultima_pesquisa_de_cada_instituto_no_mes() -> None:
    # Mesmo instituto, três pesquisas no mesmo mês, com uma de outro instituto no meio
    df = pd.DataFrame(
        {
            "data": pd.to_datetime(["2026-01-05", "2026-01-10", "2026-01-15", "2026-01-20"]),
            "ord": [1, 2, 3, 4],
            "periodo": ["Jan"] * 4,
            "instituto": ["Genial/Quaest", "Datafolha", "Genial/Quaest", "Genial/Quaest"],
            "lula": [40.0, 50.0, 44.0, 48.0],
            "flavio": [40.0, 50.0, 44.0, 48.0],
            "nulo": [20.0, 0.0, 12.0, 4.0],
            "rej_lula": [float("nan")] * 4,
            "rej_flavio": [float("nan")] * 4,
            "margem_erro": [2.0] * 4,
        }
    )
    med = medias_periodos(df).set_index("mes")
    # média de (48 do Quaest, última pesquisa) e (50 do Datafolha) = 49.0 — não a média das 4 linhas
    assert med.loc["Jan", "lula"] == 49.0
    assert med.loc["Jan", "n_intencao"] == 2  # 2 institutos, não 4 pesquisas
    assert med.loc["Jan", "n"] == 4  # total bruto de pesquisas continua 4


# ---------------------------------------------------------------------------
# Vantagem / placar
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("a", "b", "margem", "esperado"),
    [
        (46, 44, 2, "empate"),  # diferença == margem -> ainda é empate técnico
        (46.1, 44, 2, "lula"),  # diferença > margem
        (44, 46.1, 2, "flavio"),
        (45, 45, 2, "empate"),
    ],
)
def test_classificar_vantagem(a: float, b: float, margem: float, esperado: str) -> None:
    assert classificar(a, b, margem) == esperado


def test_placar_do_exemplo(df_exemplo: pd.DataFrame) -> None:
    # 11/01: 45 vs 38 (±2) -> lula | 20/01: 46 vs 39 (±2) -> lula
    # 05/02: Datafolha 47 vs 43 (±2) -> lula | 18/02: 46.95 vs 45.05 (±1) -> lula (dif 1.9 > 1)
    resultado = placar(df_exemplo, "intencao")
    assert resultado == {"lula": 4, "empate": 0, "flavio": 0, "total": 4}


def test_placar_periodos_conta_so_pesquisas_com_o_indicador(df_exemplo: pd.DataFrame) -> None:
    tabela_intencao = placar_periodos(df_exemplo, "intencao").set_index("mes")
    assert tabela_intencao.loc["Jan", "total"] == 2
    assert tabela_intencao.loc["Fev", "total"] == 2  # Datafolha e Atlas/Intel trazem intenção

    tabela_rejeicao = placar_periodos(df_exemplo, "rejeicao").set_index("mes")
    assert tabela_rejeicao.loc["Fev", "total"] == 1  # só Atlas/Intel traz rejeição em Fevereiro


# ---------------------------------------------------------------------------
# Tendência linear
# ---------------------------------------------------------------------------
def test_eixo_simples_cobre_os_valores_com_folga() -> None:
    eixo = eixo_simples([44.0, 48.0])
    assert eixo.y_min <= 44.0 - 1.5
    assert eixo.y_max >= 48.0 + 1.5
    assert eixo.y_max - eixo.y_min >= 8  # amplitude mínima


def test_eixo_intencao_mantem_nulo_abaixo_das_linhas() -> None:
    eixo = eixo_intencao([40, 50], [8, 12])
    # o maior valor de nulo, na escala do eixo direito, fica visivelmente abaixo do menor de lula/flávio
    posicao_nulo = 12 / eixo.y2_max
    posicao_menor_lf = (40 - eixo.y_min) / (eixo.y_max - eixo.y_min)
    assert posicao_nulo < posicao_menor_lf


def test_media_de_rejeicao_usa_a_ultima_pesquisa_do_instituto_que_tenha_rejeicao() -> None:
    # A pesquisa mais recente do Datafolha (20/01) não traz rejeição: para a rejeição vale a
    # anterior dele no mesmo mês (10/01); para a intenção vale a mais recente (20/01).
    nan = float("nan")
    df = pd.DataFrame(
        {
            "data": pd.to_datetime(["2026-01-10", "2026-01-15", "2026-01-20"]),
            "ord": [1, 2, 3],
            "periodo": ["Jan"] * 3,
            "instituto": ["Datafolha", "Genial/Quaest", "Datafolha"],
            "lula": [40.0, 44.0, 48.0],
            "flavio": [40.0, 44.0, 42.0],
            "nulo": [20.0, 12.0, 10.0],
            "rej_lula": [50.0, 46.0, nan],
            "rej_flavio": [40.0, 52.0, nan],
            "margem_erro": [2.0] * 3,
        }
    )
    jan = medias_periodos(df).set_index("mes").loc["Jan"]
    assert jan["n_intencao"] == 2
    assert jan["lula"] == 46.0  # (48 + 44) / 2, usando a de 20/01 do Datafolha
    assert jan["n_rejeicao"] == 2  # Datafolha (10/01) e Quaest (15/01)
    assert jan["rej_lula"] == 48.0  # (50 + 46) / 2
    assert jan["rej_flavio"] == 46.0  # (40 + 52) / 2


def test_periodo_geral_divide_outubro_por_domingo() -> None:
    from datetime import date

    from pesquisas_eleitorais.config import domingos_de_outubro, periodo_geral

    assert [d.day for d in domingos_de_outubro(2026)] == [4, 11, 18, 25]
    esperado = {1: "Dom1", 4: "Dom1", 5: "Dom2", 11: "Dom2", 12: "Dom3", 18: "Dom3", 19: "Dom4", 25: "Dom4"}
    for dia, periodo in esperado.items():
        assert periodo_geral(date(2026, 10, dia)) == periodo
    assert periodo_geral(date(2026, 9, 30)) == "Set"


def test_medias_periodos_usa_uma_pesquisa_por_instituto_em_cada_semana() -> None:
    from pesquisas_eleitorais.metrics import medias_periodos

    nan = float("nan")
    df = pd.DataFrame(
        {
            "data": pd.to_datetime(["2026-10-06", "2026-10-10", "2026-10-13"]),
            "ord": [1, 2, 3],
            "periodo": ["Dom2", "Dom2", "Dom3"],
            "instituto": ["Datafolha", "Datafolha", "Datafolha"],
            "lula": [40.0, 44.0, 46.0],
            "flavio": [40.0, 46.0, 45.0],
            "nulo": [20.0, 10.0, 9.0],
            "rej_lula": [50.0, nan, 48.0],
            "rej_flavio": [40.0, nan, 46.0],
            "margem_erro": [2.0] * 3,
        }
    )
    med = medias_periodos(df).set_index("mes")
    assert list(med.index) == ["Dom2", "Dom3"]
    assert med.loc["Dom2", "lula"] == 44.0  # só a de 10/10 entra na semana
    assert med.loc["Dom2", "rej_lula"] == 50.0  # rejeição: a mais recente da semana COM rejeição
    assert med.loc["Dom3", "n_intencao"] == 1


def test_placar_periodos_divide_outubro_em_quatro_semanas() -> None:
    from pesquisas_eleitorais.data import carregar
    from pesquisas_eleitorais.metrics import placar_periodos

    df = carregar("data/pesquisas.csv")
    por_semana = placar_periodos(df, "intencao")
    nomes = list(por_semana["mes_nome"])
    assert nomes[-4:] == ["Out 1 (01–04/10)", "Out 2 (05–11/10)", "Out 3 (12–18/10)", "Out 4 (19–25/10)"]
    # nada se perde: as quatro semanas somam todas as pesquisas de outubro com intenção de voto
    outubro = df[(df["data"] >= "2026-10-01") & df["lula"].notna() & df["flavio"].notna()]
    assert por_semana.tail(4)["total"].sum() == len(outubro)


def test_resultado_final_fecha_100_e_aparece_nos_graficos_de_intencao() -> None:
    from pesquisas_eleitorais.charts import grafico_intencao_mensal
    from pesquisas_eleitorais.config import RESULTADO_FINAL
    from pesquisas_eleitorais.data import carregar
    from pesquisas_eleitorais.metrics import medias_periodos

    assert round(RESULTADO_FINAL["lula"] + RESULTADO_FINAL["flavio"], 2) == 100
    fig = grafico_intencao_mensal(medias_periodos(carregar("data/pesquisas.csv")))
    textos = [a.text for a in fig.layout.annotations]
    assert any("Votos válidos" in t for t in textos)
    assert any("Resultado final" in t and "51.8%" in t for t in textos)


def test_placar_tem_uma_caixinha_por_pesquisa() -> None:
    from pesquisas_eleitorais.charts import grafico_placar
    from pesquisas_eleitorais.data import carregar
    from pesquisas_eleitorais.metrics import placar_periodos

    df = carregar("data/pesquisas.csv")
    fig = grafico_placar(df, "intencao")
    tabela = placar_periodos(df, "intencao")
    caixas = [t for t in fig.data if t.showlegend is False]
    assert len(caixas) == tabela["total"].max()
    # somando as caixinhas existentes de cada linha, sai o total de pesquisas do período
    for i, total in enumerate(tabela["total"]):
        assert sum(1 for t in caixas if t.x[i] == 1) == total


def test_erro_das_ultimas_pesquisas_compara_com_o_resultado_oficial() -> None:
    from pesquisas_eleitorais.metrics import erro_ultimas_pesquisas, resumo_erro

    resultado = {"data": pd.Timestamp("2026-10-25").date(), "lula": 50.0, "flavio": 50.0}
    df = pd.DataFrame(
        {
            "data": pd.to_datetime(["2026-03-01", "2026-10-10", "2026-10-20", "2026-10-22"]),
            "ord": [1, 2, 3, 4],
            "instituto": ["Antigo", "A", "A", "B"],  # "Antigo" só tem pesquisa de antes do 1º turno
            "lula": [49.0, 40.0, 44.0, 47.0],
            "flavio": [51.0, 50.0, 46.0, 43.0],
        }
    )
    erros = erro_ultimas_pesquisas(df, resultado)
    assert list(erros["instituto"]) == ["A", "B"]  # só a mais recente de cada; sem o instituto antigo
    assert round(erros.loc[0, "erro"], 2) == round(44 / 90 * 100 - 50, 2)  # A: 48,89 - 50
    assert erros.loc[1, "erro"] > 0  # B superestimou Lula (47 / 90 = 52,2%)
    r = resumo_erro(erros)
    assert r["n"] == 2 and r["subestimaram_lula"] == 1
    assert r["perto_nome"] == "A"


def test_filtros_trazem_todos_os_institutos_e_valores_coerentes() -> None:
    from pesquisas_eleitorais.data import carregar
    from pesquisas_eleitorais.filtros import construir_filtros, para_json_seguro
    from pesquisas_eleitorais.metrics import medias_periodos

    df = carregar("data/pesquisas.csv")
    geral = medias_periodos(df)
    f = construir_filtros(df, geral)
    assert set(f["variantes"]) == {"", *df["instituto"].unique()}
    ultimo = geral.iloc[-1]
    todos = f["variantes"][""]["kpis"][ultimo["mes"]]["intencao"]
    assert todos[0]["valor"] == f"{ultimo['lula']:.1f}%"  # o cartão é a média do último período
    # um instituto só: o valor é o da pesquisa mais recente dele no período, sem média com os outros
    quaest = df[(df["instituto"] == "Genial/Quaest") & (df["periodo"] == ultimo["mes"])].sort_values("data")
    v = f["variantes"]["Genial/Quaest"]["kpis"][ultimo["mes"]]["intencao"]
    assert v[0]["valor"] == f"{quaest.iloc[-1]['lula']:.1f}%"
    assert "média" not in v[0]["rotulo"]
    # instituto sem rejeição: sem gráfico de rejeição e sem períodos no placar de rejeição
    assert f["variantes"]["Colectta"]["fig_rejeicao"] is None
    assert f["variantes"]["Colectta"]["placar"]["rejeicao"] == []
    # as categorias de cada gráfico batem com a lista de períodos da variante (o recorte De–Até usa isso)
    for nome, variante in f["variantes"].items():
        assert len(variante["fig_intencao"]["data"][0]["x"]) == len(variante["periodos"]), nome
    assert "</" not in para_json_seguro(f)  # seguro para embutir em <script>


def test_simulador_todos_e_media_simples_igual_a_media_do_dashboard() -> None:
    from pesquisas_eleitorais.analises import INCLUSOES, PESOS, simulador
    from pesquisas_eleitorais.config import RESULTADO_FINAL
    from pesquisas_eleitorais.data import carregar
    from pesquisas_eleitorais.metrics import medias_periodos

    df = carregar("data/pesquisas.csv")
    med = medias_periodos(df).set_index("mes")
    cenarios = simulador(df, list(med.index))
    for periodo, lista in cenarios.items():
        base = next(c for c in lista if c["inclusao"] == "todos" and c["peso"] == "simples")
        # o cenário "todos + média simples" tem que ser exatamente a média mostrada nos gráficos
        assert (base["lula"], base["flavio"], base["nulo"]) == tuple(med.loc[periodo, ["lula", "flavio", "nulo"]]), (
            periodo
        )
        assert base["n"] == med.loc[periodo, "n_intencao"]
    ultimo = cenarios["Dom4"]
    assert len(ultimo) == len(INCLUSOES) * len(PESOS)  # os 9 cenários existem em Out 4
    for c in ultimo:  # o erro é sempre "válidos de Lula − resultado oficial"
        assert abs(c["erro"] - (c["validos_lula"] - RESULTADO_FINAL["lula"])) <= 0.11


def test_mapa_de_calor_ranking_e_destaques() -> None:
    from pesquisas_eleitorais.analises import destaques, mudanca, ranking, tabela_calor
    from pesquisas_eleitorais.data import carregar
    from pesquisas_eleitorais.metrics import medias_periodos

    df = carregar("data/pesquisas.csv")
    calor = tabela_calor(df)
    assert list(calor.columns) == ["Set", "Dom1", "Dom2", "Dom3", "Dom4"]
    # diferença Flávio − Lula (válidos) da última do Datafolha em Out 4: 48/(47+48)*200 - 100
    assert round(calor.loc["Datafolha", "Dom4"], 2) == round(48 / 95 * 200 - 100, 2)
    m = mudanca(df)
    assert (m["variacao"].round(6) == (m["fim"] - m["inicio"]).round(6)).all()
    r = ranking(df)
    assert len(r["lula"]) == len(r["flavio"]) == 5
    assert r["lula"][0]["validos"] >= r["lula"][1]["validos"]
    geral = medias_periodos(df)
    ordem = list(geral["mes"])
    textos = destaques(df, geral, geral, "Dom4", ordem, None)
    assert [t["titulo"] for t in textos][:2] == ["Placar do período", "Votos válidos"]
    assert "Lula 51.8%" in textos[1]["texto"]  # cita o resultado oficial em períodos do 2º turno
