"""Gráficos do dashboard, todos desenhados em Python com Plotly.

As funções que precisam de interação (zoom por mês, camadas, troca de instituto)
devolvem, junto com a figura, um dicionário de configuração calculado aqui em
Python. O HTML só aplica essas configurações via `Plotly.relayout/restyle/update`.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import (
    COR_FLAVIO,
    COR_GRADE,
    COR_GUIA_ESCURO,
    COR_LULA,
    COR_NULO,
    COR_PLACAR_EMPATE,
    COR_PLACAR_EMPATE_LINHA,
    COR_PLACAR_FLAVIO,
    COR_PLACAR_FLAVIO_LINHA,
    COR_PLACAR_LULA,
    COR_PLACAR_LULA_LINHA,
    COR_REGUA,
    COR_TEXTO,
    ESPESSURA_GUIA,
    FONTE,
    HOVER_BORDA,
    HOVER_FLAVIO,
    HOVER_FUNDO,
    HOVER_LULA,
    HOVER_TEXTO,
    MESES_CALENDARIO,
    RESULTADO_FINAL,
)
from .metrics import (
    eixo_intencao,
    eixo_simples,
    placar_periodos,
)

MAX_ROTULOS = 14  # acima disso, o gráfico por instituto não escreve os valores nos pontos


def _layout(altura: int, **extra: Any) -> dict[str, Any]:
    """Layout comum: fundo transparente e tons neutros (funcionam em tema claro e escuro)."""
    base: dict[str, Any] = {
        "height": altura,
        "font": {"family": FONTE, "size": 12, "color": COR_TEXTO},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "margin": {"l": 52, "r": 52, "t": 28, "b": 48},
        "showlegend": False,
        "hoverlabel": {
            "bgcolor": HOVER_FUNDO,
            "bordercolor": HOVER_BORDA,
            "font": {"family": FONTE, "color": HOVER_TEXTO, "size": 12},
        },
    }
    return base | extra


def _guia_x() -> dict[str, Any]:
    """Linha-guia vertical do hover unificado: violeta fraca, bem fina e presa aos pontos."""
    return {
        "showspikes": True,
        "spikemode": "across",
        "spikesnap": "data",
        "spikedash": "solid",
        "spikethickness": ESPESSURA_GUIA,
        "spikecolor": COR_GUIA_ESCURO,
    }


def _regua(n: int) -> list[dict[str, Any]]:
    """Risquinhos leves, como uma régua, na divisa entre um período e o seguinte (eixo x)."""
    return [
        {
            "type": "line",
            "xref": "x",
            "yref": "paper",
            "x0": i - 0.5,
            "x1": i - 0.5,
            "y0": 0,
            "y1": -0.035,
            "line": {"color": COR_REGUA, "width": 1},
            "layer": "below",
        }
        for i in range(n + 1)
    ]


def _eixo_periodos(fig: go.Figure, med: pd.DataFrame, coluna_n: str) -> None:
    """Legenda curta no eixo ("Jan", "Out 1"...) e régua; o hover continua mostrando o nome completo."""
    n = len(med)
    textos = [f"{r.mes_abrev}<br>{getattr(r, coluna_n)} inst." for r in med.itertuples()]
    fig.update_xaxes(tickmode="array", tickvals=list(range(n)), ticktext=textos)
    fig.update_layout(shapes=_regua(n))


def _validos(lula: pd.Series | list[float], flavio: pd.Series | list[float]) -> tuple[list[float], list[float]]:
    """Votos válidos (%) de Lula e de Flávio: cada um sobre a soma dos dois (Nulo/Branco/NS fora)."""
    v_l, v_f = [], []
    for a, b in zip(lula, flavio, strict=True):
        if pd.isna(a) or pd.isna(b) or (a + b) == 0:
            v_l.append(float("nan"))
            v_f.append(float("nan"))
        else:
            v_l.append(float(a) / float(a + b) * 100)
            v_f.append(float(b) / float(a + b) * 100)
    return v_l, v_f


def _caixa_validos(titulo: str, lula: float, flavio: float, *, y: float) -> dict[str, Any]:
    """Caixinha (annotation opaca) com os votos válidos, acima do gráfico e alinhada à direita."""
    return {
        "text": (
            f"<b>Votos válidos</b> · {titulo}<br>"
            f'<span style="color:{HOVER_LULA}"><b>Lula {lula:.1f}%</b></span>'
            "  ×  "
            f'<span style="color:{HOVER_FLAVIO}"><b>Flávio {flavio:.1f}%</b></span>'
        ),
        "xref": "paper",
        "yref": "paper",
        "x": 1,
        "y": y,
        "xanchor": "right",
        "yanchor": "bottom",
        "showarrow": False,
        "align": "right",
        "bgcolor": HOVER_FUNDO,
        "bordercolor": HOVER_BORDA,
        "borderwidth": 1,
        "borderpad": 6,
        "font": {"family": FONTE, "size": 11, "color": HOVER_TEXTO},
    }


def _caixa_resultado(titulo_validos: str, *, y: float) -> dict[str, Any]:
    """Caixinha com o resultado oficial do 2º turno, à esquerda da dos votos válidos."""
    r = RESULTADO_FINAL
    caixa = _caixa_validos("", r["lula"], r["flavio"], y=y)
    caixa["text"] = (
        f"<b>Resultado final</b> · 2º turno ({r['data']:%d/%m})<br>"
        f'<span style="color:{HOVER_LULA}"><b>Lula {r["lula"]:.1f}%</b></span>'
        "  ×  "
        f'<span style="color:{HOVER_FLAVIO}"><b>Flávio {r["flavio"]:.1f}%</b></span>'
    )
    # desloca para a esquerda a largura estimada da caixinha dos votos válidos (+ um respiro)
    caixa["xshift"] = -(len(f"Votos válidos · {titulo_validos}") * 6.3 + 14 + 10)
    return caixa


def _serie(
    nome: str,
    x: list[str],
    y: pd.Series | list[float],
    cor: str,
    posicoes: list[str] | str,
    *,
    tracejado: bool = False,
    com_texto: bool = True,
    validos: list[float] | None = None,
) -> go.Scatter:
    valores = [None if pd.isna(v) else float(v) for v in y]
    if validos is None:
        extra: dict[str, Any] = {"hovertemplate": f"{nome}: %{{y:.1f}}%<extra></extra>"}
    else:  # mostra, junto da intenção, a taxa de votos válidos daquele ponto
        extra = {
            "customdata": [None if pd.isna(v) else float(v) for v in validos],
            "hovertemplate": f"{nome}: %{{y:.1f}}% · válidos %{{customdata:.1f}}%<extra></extra>",
        }
    return go.Scatter(
        x=x,
        y=valores,
        name=nome,
        mode="lines+markers+text" if com_texto else "lines+markers",
        text=[f"{v:.1f}" if v is not None else "" for v in valores],
        textposition=posicoes,
        textfont={"color": cor, "size": 11},
        line={"color": cor, "width": 2 if tracejado else 2.5, "dash": "dash" if tracejado else "solid"},
        marker={"size": 7 if tracejado else 9, "color": "white", "line": {"color": cor, "width": 2.5}},
        connectgaps=True,
        **extra,
    )


def _posicoes(lula: pd.Series, flavio: pd.Series) -> tuple[list[str], list[str]]:
    """Rótulo do maior valor acima do ponto e o do menor abaixo, para não se sobreporem."""
    acima = (lula >= flavio).tolist()
    return (
        ["top center" if a else "bottom center" for a in acima],
        ["bottom center" if a else "top center" for a in acima],
    )


# ---------------------------------------------------------------------------
# Médias mensais
# ---------------------------------------------------------------------------
def grafico_intencao_mensal(med: pd.DataFrame) -> go.Figure:
    """Lula e Flávio no eixo esquerdo (ampliado); Nulo/Branco/NS no eixo direito, mais embaixo."""
    eixo = eixo_intencao(pd.concat([med["lula"], med["flavio"]]), med["nulo"])
    rotulos = [f"{r.mes_nome}<br>{r.n_intencao} institutos" for r in med.itertuples()]  # título do hover
    pos_l, pos_f = _posicoes(med["lula"], med["flavio"])
    val_l, val_f = _validos(med["lula"], med["flavio"])

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(_serie("Lula", rotulos, med["lula"], COR_LULA, pos_l, validos=val_l), secondary_y=False)
    fig.add_trace(_serie("Flávio", rotulos, med["flavio"], COR_FLAVIO, pos_f, validos=val_f), secondary_y=False)
    fig.add_trace(
        _serie("Nulo/Branco/NS", rotulos, med["nulo"], COR_NULO, "bottom center", tracejado=True),
        secondary_y=True,
    )
    ultimo = med.iloc[-1]  # período mais recente: é o que a caixinha de votos válidos mostra
    titulo = str(ultimo["mes_nome"])
    caixas = [
        _caixa_validos(titulo, val_l[-1], val_f[-1], y=1.02),
        _caixa_resultado(titulo, y=1.02),
    ]
    fig.update_layout(
        **_layout(380, hovermode="x unified", margin={"l": 52, "r": 52, "t": 64, "b": 56}, annotations=caixas)
    )
    fig.update_xaxes(type="category", showgrid=False, tickangle=0, **_guia_x())
    _eixo_periodos(fig, med, "n_intencao")
    fig.update_yaxes(
        range=[eixo.y_min, eixo.y_max],
        dtick=eixo.passo,
        ticksuffix="%",
        gridcolor=COR_GRADE,
        zeroline=False,
        secondary_y=False,
    )
    fig.update_yaxes(
        range=[0, eixo.y2_max],
        tickvals=list(eixo.y2_ticks),
        ticksuffix="%",
        showgrid=False,
        zeroline=False,
        secondary_y=True,
    )
    return fig


def grafico_rejeicao_mensal(med: pd.DataFrame) -> go.Figure:
    eixo = eixo_simples(pd.concat([med["rej_lula"], med["rej_flavio"]]))
    rotulos = [f"{r.mes_nome}<br>{r.n_rejeicao} institutos" for r in med.itertuples()]
    pos_l, pos_f = _posicoes(med["rej_lula"], med["rej_flavio"])

    fig = go.Figure()
    fig.add_trace(_serie("Rejeição Lula", rotulos, med["rej_lula"], COR_LULA, pos_l))
    fig.add_trace(_serie("Rejeição Flávio", rotulos, med["rej_flavio"], COR_FLAVIO, pos_f))
    fig.update_layout(**_layout(380, hovermode="x unified", margin={"l": 52, "r": 52, "t": 28, "b": 56}))
    fig.update_xaxes(type="category", showgrid=False, tickangle=0, **_guia_x())
    _eixo_periodos(fig, med, "n_rejeicao")
    fig.update_yaxes(
        range=[eixo.y_min, eixo.y_max],
        dtick=eixo.passo,
        ticksuffix="%",
        gridcolor=COR_GRADE,
        zeroline=False,
    )
    return fig


# ---------------------------------------------------------------------------
# Placar (visão "todos os meses")
# ---------------------------------------------------------------------------
def grafico_placar(df: pd.DataFrame, tipo: str) -> go.Figure:
    """Placar por período: uma caixinha por pesquisa, coladas lado a lado (Lula, empate e Flávio)."""
    tabela = placar_periodos(df, tipo)  # type: ignore[arg-type]
    nomes = {
        "intencao": ("Lula à frente", "Flávio à frente"),
        "rejeicao": ("Lula mais rejeitado", "Flávio mais rejeitado"),
    }[tipo]
    estilos = (
        ("lula", nomes[0], COR_PLACAR_LULA, COR_PLACAR_LULA_LINHA),
        ("empate", "Empate técnico", COR_PLACAR_EMPATE, COR_PLACAR_EMPATE_LINHA),
        ("flavio", nomes[1], COR_PLACAR_FLAVIO, COR_PLACAR_FLAVIO_LINHA),
    )
    fig = go.Figure()
    # entradas da legenda (traços vazios): as caixinhas em si não aparecem na legenda
    for _, nome, cor, linha in estilos:
        fig.add_trace(
            go.Bar(
                y=[tabela["mes_nome"].iloc[0]],
                x=[None],
                name=nome,
                orientation="h",
                marker={"color": cor, "line": {"color": linha, "width": 1.2}},
                hoverinfo="skip",
            )
        )
    resumo = [
        f"{nomes[0]}: {r.lula} · Empate técnico: {r.empate} · {nomes[1]}: {r.flavio}" for r in tabela.itertuples()
    ]
    cores: list[list[str]] = []
    linhas: list[list[str]] = []
    for r in tabela.itertuples():  # cor da k-ésima caixinha de cada linha: Lula, depois empate, depois Flávio
        fila = [
            (cor, linha)
            for q, (_, _, cor, linha) in zip((r.lula, r.empate, r.flavio), estilos, strict=True)
            for _ in range(q)
        ]
        cores.append([c for c, _ in fila])
        linhas.append([ln for _, ln in fila])
    for k in range(int(tabela["total"].max())):
        existe = [k < len(c) for c in cores]
        fig.add_trace(
            go.Bar(
                y=tabela["mes_nome"],
                x=[1 if e else None for e in existe],
                orientation="h",
                showlegend=False,
                marker={
                    "color": [c[k] if e else "rgba(0,0,0,0)" for c, e in zip(cores, existe, strict=True)],
                    "line": {
                        "color": [ln[k] if e else "rgba(0,0,0,0)" for ln, e in zip(linhas, existe, strict=True)],
                        "width": 1,
                    },
                },
                customdata=resumo,
                hovertemplate="%{y}<br>%{customdata}<extra></extra>",
            )
        )
    fig.update_layout(
        **_layout(
            90 + 32 * len(tabela),
            barmode="stack",
            bargap=0.3,
            showlegend=True,
            legend={
                "orientation": "h",
                "y": 1.0,
                "yanchor": "bottom",
                "x": 0,
                "font": {"size": 11},
                "itemsizing": "constant",
            },
            margin={"l": 118, "r": 20, "t": 40, "b": 30},
        )
    )
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont={"size": 12}, automargin=True)
    fig.update_xaxes(
        showgrid=True, gridcolor="rgba(148, 163, 184, 0.14)", zeroline=False, dtick=10, ticks="", tickfont={"size": 11}
    )
    return fig


# ---------------------------------------------------------------------------
# Erro das últimas pesquisas em relação ao resultado oficial
# ---------------------------------------------------------------------------
def grafico_erro_pesquisas(erros: pd.DataFrame, media: float) -> go.Figure:
    """Barras horizontais: erro (em pontos) na parcela de Lula nos votos válidos, por instituto."""
    r = RESULTADO_FINAL
    cores = [COR_PLACAR_FLAVIO if e < 0 else COR_PLACAR_LULA for e in erros["erro"]]
    detalhes = [
        f"<b>{x.instituto}</b> ({x.data:%d/%m})<br>"
        f"Pesquisa (válidos): Lula {x.validos_lula:.1f}% × Flávio {x.validos_flavio:.1f}%<br>"
        f"Resultado: Lula {r['lula']:.1f}% × Flávio {r['flavio']:.1f}%<br>"
        f"Erro na parcela de Lula: {x.erro:+.1f} p.p."
        for x in erros.itertuples()
    ]
    fig = go.Figure(
        go.Bar(
            y=erros["instituto"],
            x=erros["erro"],
            orientation="h",
            marker={"color": cores, "line": {"color": COR_PLACAR_LULA_LINHA, "width": 1}},
            text=[f"{e:+.1f}" for e in erros["erro"]],
            textposition="outside",
            textfont={"size": 11},
            cliponaxis=False,
            customdata=detalhes,
            hovertemplate="%{customdata}<extra></extra>",
        )
    )
    limite = max(1.0, float(erros["erro"].abs().max())) + 1.2
    fig.add_vline(x=0, line={"color": COR_REGUA, "width": 1.5})
    fig.add_vline(x=media, line={"color": COR_GUIA_ESCURO, "width": 1, "dash": "dot"})
    fig.update_layout(
        **_layout(
            96 + 27 * len(erros),
            bargap=0.35,
            showlegend=False,
            margin={"l": 140, "r": 40, "t": 56, "b": 44},
            annotations=[
                {
                    "text": f"média {media:+.1f}",
                    "x": media,
                    "xref": "x",
                    "y": 1.0,
                    "yref": "paper",
                    "yanchor": "bottom",
                    "showarrow": False,
                    "font": {"size": 11},
                },
                {
                    "text": "◀ deu menos votos a Lula que as urnas",
                    "x": 0,
                    "xref": "paper",
                    "y": 1.12,
                    "yref": "paper",
                    "xanchor": "left",
                    "showarrow": False,
                    "font": {"size": 11},
                },
                {
                    "text": "deu mais votos a Lula que as urnas ▶",
                    "x": 1,
                    "xref": "paper",
                    "y": 1.12,
                    "yref": "paper",
                    "xanchor": "right",
                    "showarrow": False,
                    "font": {"size": 11},
                },
            ],
        )
    )
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont={"size": 12}, automargin=True)
    fig.update_xaxes(
        range=[-limite, limite],
        zeroline=False,
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.14)",
        ticksuffix=" p.p.",
        tickfont={"size": 11},
    )
    return fig


# ---------------------------------------------------------------------------
# Por instituto (um só gráfico; o HTML escolhe qual instituto mostrar)
# ---------------------------------------------------------------------------
TRACOS_POR_INSTITUTO = 5  # Lula, Flávio, Nulo (linha 1) + Rejeição Lula e Flávio (linha 2)


def lista_institutos(df: pd.DataFrame) -> list[str]:
    return sorted(df["instituto"].unique(), key=str.casefold)


def _rotulos(g: pd.DataFrame) -> list[str]:
    # Mês civil abreviado (não o código interno "mes", que em outubro vira "Out1"/"Out2").
    return [f"{d:%d/%m}<br>{MESES_CALENDARIO[d.month - 1]}" for d in g["data"]]


def grafico_instituto(df: pd.DataFrame) -> tuple[go.Figure, dict[str, Any]]:
    """Figura com os traços de todos os institutos (só o primeiro visível) e a config de cada um."""
    institutos = lista_institutos(df)
    rotulos_secao = [
        {
            "text": "INTENÇÃO DE VOTO",
            "xref": "paper",
            "yref": "paper",
            "x": 0,
            "y": 1.06,
            "showarrow": False,
            "font": {"size": 11, "color": COR_TEXTO},
            "xanchor": "left",
        },
        {
            "text": "REJEIÇÃO",
            "xref": "paper",
            "yref": "paper",
            "x": 0,
            "y": 0.40,
            "showarrow": False,
            "font": {"size": 11, "color": COR_TEXTO},
            "xanchor": "left",
        },
    ]
    fig = make_subplots(
        rows=2,
        cols=1,
        specs=[[{"secondary_y": True}], [{"secondary_y": False}]],
        vertical_spacing=0.12,
        row_heights=[0.55, 0.45],
    )
    total = len(institutos) * TRACOS_POR_INSTITUTO
    config: dict[str, Any] = {}

    for i, nome in enumerate(institutos):
        g = df[df["instituto"] == nome]
        gi, gr = g[g["lula"].notna()], g[g["rej_lula"].notna()]
        visivel = i == 0
        texto = len(gi) <= MAX_ROTULOS
        rot_i, rot_r = _rotulos(gi), _rotulos(gr)
        pos_l, pos_f = _posicoes(gi["lula"], gi["flavio"])
        pos_rl, pos_rf = _posicoes(gr["rej_lula"], gr["rej_flavio"])
        val_l, val_f = _validos(gi["lula"], gi["flavio"])

        tracos = [
            (_serie("Lula", rot_i, gi["lula"], COR_LULA, pos_l, com_texto=texto, validos=val_l), 1, False),
            (_serie("Flávio", rot_i, gi["flavio"], COR_FLAVIO, pos_f, com_texto=texto, validos=val_f), 1, False),
            (
                _serie("Nulo/Branco/NS", rot_i, gi["nulo"], COR_NULO, "bottom center", tracejado=True, com_texto=texto),
                1,
                True,
            ),
            (_serie("Rejeição Lula", rot_r, gr["rej_lula"], COR_LULA, pos_rl, com_texto=texto), 2, False),
            (_serie("Rejeição Flávio", rot_r, gr["rej_flavio"], COR_FLAVIO, pos_rf, com_texto=texto), 2, False),
        ]
        for traco, linha, secundario in tracos:
            traco.visible = visivel
            fig.add_trace(traco, row=linha, col=1, secondary_y=secundario if linha == 1 else None)

        mascara = [False] * total
        for k in range(TRACOS_POR_INSTITUTO):
            mascara[i * TRACOS_POR_INSTITUTO + k] = True

        ei = eixo_intencao(pd.concat([gi["lula"], gi["flavio"]]), gi["nulo"])
        layout: dict[str, Any] = {
            "yaxis.range": [ei.y_min, ei.y_max],
            "yaxis.dtick": ei.passo,
            "yaxis2.range": [0, ei.y2_max],
            "yaxis2.tickvals": list(ei.y2_ticks),
        }
        ultima = gi.iloc[-1]  # pesquisa mais recente do instituto: a caixinha mostra os válidos dela
        titulo = f"última pesquisa ({ultima['data']:%d/%m})"
        caixa = _caixa_validos(titulo, val_l[-1], val_f[-1], y=1.0)
        rotulos_secao_i = [*rotulos_secao, caixa, _caixa_resultado(titulo, y=1.0)]
        if len(gr):
            er = eixo_simples(pd.concat([gr["rej_lula"], gr["rej_flavio"]]))
            layout |= {"yaxis3.range": [er.y_min, er.y_max], "yaxis3.dtick": er.passo, "annotations": rotulos_secao_i}
        else:
            layout |= {
                "yaxis3.range": [40, 52],
                "yaxis3.dtick": 2,
                "annotations": [
                    *rotulos_secao_i,
                    {
                        "text": "Instituto sem dados de rejeição",
                        "xref": "paper",
                        "yref": "paper",
                        "x": 0.5,
                        "y": 0.17,
                        "showarrow": False,
                        "font": {"size": 14, "color": COR_TEXTO},
                    },
                ],
            }
        config[nome] = {"visible": mascara, "layout": layout}

    inicial = config[institutos[0]]["layout"]
    fig.update_layout(**_layout(660, hovermode="x unified", margin={"l": 52, "r": 52, "t": 56, "b": 40}))
    fig.update_xaxes(type="category", showgrid=False, tickangle=0, **_guia_x())
    fig.update_yaxes(ticksuffix="%", gridcolor=COR_GRADE, zeroline=False)
    fig.update_yaxes(showgrid=False, row=1, col=1, secondary_y=True)
    fig.update_layout(
        yaxis={"range": inicial["yaxis.range"], "dtick": inicial["yaxis.dtick"]},
        yaxis2={"range": inicial["yaxis2.range"], "tickvals": inicial["yaxis2.tickvals"]},
        yaxis3={"range": inicial["yaxis3.range"], "dtick": inicial["yaxis3.dtick"]},
        annotations=inicial["annotations"],
    )
    return fig, config
