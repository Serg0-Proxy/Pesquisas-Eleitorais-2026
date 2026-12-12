"""Testes do histórico dos 2ºs turnos (data/historico*.csv e historico.py)."""

from pathlib import Path

import pandas as pd
import pytest

from pesquisas_eleitorais.config import RESULTADO_FINAL
from pesquisas_eleitorais.data import carregar
from pesquisas_eleitorais.historico import (
    carregar_historico,
    dados_historico,
    erros_historicos,
    resumo_historico,
)
from pesquisas_eleitorais.metrics import erro_ultimas_pesquisas

PASTA = Path("data")


@pytest.fixture(scope="module")
def erros_2026() -> pd.DataFrame:
    return erro_ultimas_pesquisas(carregar(PASTA / "pesquisas.csv"), RESULTADO_FINAL)


def test_arquivos_do_historico_sao_coerentes() -> None:
    eleicoes, pesquisas = carregar_historico(PASTA)
    assert list(eleicoes["ano"]) == [1989, 2002, 2006, 2010, 2014, 2018, 2022, 2026]
    assert ((eleicoes["vencedor_pct"] + eleicoes["perdedor_pct"]).round(2) == 100).all()
    assert set(pesquisas["eleicao"]) <= set(eleicoes["ano"])
    assert pesquisas["base"].isin(["validos", "totais"]).all()
    assert not pesquisas.duplicated(["eleicao", "instituto"]).any()  # uma (a última) pesquisa por instituto
    assert pesquisas["fonte"].notna().all()  # toda pesquisa tem fonte registrada
    # a pesquisa que só divulga válidos precisa fechar 100
    so_validos = pesquisas[pesquisas["base"] == "validos"]
    assert ((so_validos["vencedor"] + so_validos["perdedor"]).round(1) == 100).all()
    # a data de cada pesquisa é anterior ao 2º turno do ano dela
    assert (pesquisas["data"].str[:4].astype(int) == pesquisas["eleicao"]).all()


def test_2026_bate_com_o_erro_do_projeto(erros_2026: pd.DataFrame) -> None:
    eleicoes, pesquisas = carregar_historico(PASTA)
    resumo = resumo_historico(eleicoes, erros_historicos(eleicoes, pesquisas, erros_2026)).set_index("ano")
    r = resumo.loc[2026]
    assert r["n"] == len(erros_2026) == 20
    assert r["erro_medio"] == pytest.approx(erros_2026["erro"].mean())  # igual ao cartão do erro por instituto
    assert r["subestimaram"] == 20 and r["acertaram"] == 3
    assert resumo.loc[1989, "n"] == 1 and resumo.loc[2002, "n"] == 4  # CESOP/Unicamp (1989) e Fernando Rodrigues (2002)
    assert resumo.loc[2002, "erro_medio"] == pytest.approx((62 + 64 + 64 + 65.1) / 4 - 61.27)
    assert resumo.loc[1989, "erro_medio"] == pytest.approx(48.7 / (48.7 + 41.8) * 100 - 53.03)
    assert resumo.loc[1989, "poucos"] and resumo.loc[2006, "poucos"] and not resumo.loc[2022, "poucos"]


def test_tela_historica_traz_cartoes_e_grafico(erros_2026: pd.DataFrame) -> None:
    d = dados_historico(PASTA, erros_2026)
    titulos = [c["titulo"] for c in d["cartoes"]]
    assert titulos == ["Virada inédita", "Todos subestimaram o vencedor", "Quem apontava o perdedor", "Tamanho do erro"]
    virada = d["cartoes"][0]["texto"]
    assert "pela primeira vez desde 1989" in virada and "Flávio teve 47.03%" in virada
    assert "Lula venceu com 51.79%" in virada
    fig = d["figura"]
    assert fig.layout.dragmode is False  # sem zoom
    assert [t.name for t in fig.data] == ["Apontavam o vencedor", "Apontavam o perdedor"]
    assert sum("(poucos)" in a.text for a in fig.layout.annotations) == 5  # 1989, 2002, 2006, 2010 e 2018


def test_eixo_dos_anos_usa_posicoes_numericas_e_faixa_fixa(erros_2026: pd.DataFrame) -> None:
    """Anos em texto viravam números nas anotações e esticavam o eixo até ~2095 (gráfico quebrado no navegador)."""
    fig = dados_historico(PASTA, erros_2026)["figura"]
    anos = ["1989", "2002", "2006", "2010", "2014", "2018", "2022", "2026"]
    assert list(fig.layout.yaxis.ticktext) == anos and list(fig.layout.yaxis.tickvals) == list(range(8))
    assert tuple(fig.layout.yaxis.range) == (7.5, -0.5) and fig.layout.yaxis.autorange is False
    assert all(list(t.y) == list(range(8)) for t in fig.data)  # uma barra por eleição
    # um rótulo por eleição, dentro da faixa dela (logo acima da barra)
    assert [round(a.y + 0.24) for a in fig.layout.annotations] == list(range(8))
    assert all(a.xref == "paper" and a.x == 0 and a.yanchor == "bottom" for a in fig.layout.annotations)
    assert any(a.text.endswith("1 instituto (poucos)") for a in fig.layout.annotations)


def test_grafico_historico_e_estatico_e_com_numeros_em_pe(erros_2026: pd.DataFrame) -> None:
    fig = dados_historico(PASTA, erros_2026)["figura"]
    assert fig.layout.legend.itemclick is False and fig.layout.legend.itemdoubleclick is False  # sem esconder barras
    assert all(t.textangle == 0 for t in fig.data)  # números horizontais, nunca deitados


def test_fontes_embutidas_no_html() -> None:
    """Oswald e EB Garamond vão em base64 dentro do HTML (o arquivo offline não depende da internet)."""
    from pesquisas_eleitorais.build import FONTES, _css_fontes

    css = _css_fontes()
    assert css.count("@font-face") == len(FONTES) == 9
    assert "fonts.googleapis" not in css and "data:font/woff2;base64," in css
    assert "font-family: 'Oswald'" in css and "font-family: 'EB Garamond'" in css
