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
    COR_BORDA_BARRA,
    COR_FLAVIO,
    COR_FUNDO_PONTO,
    COR_GRADE,
    COR_LULA,
    COR_MEDIA,
    COR_NULO,
    COR_PLACAR_EMPATE,
    COR_PLACAR_FLAVIO,
    COR_PLACAR_LULA,
    COR_REGUA,
    COR_TEXTO,
    FONTE,
    FONTE_ROTULO,
    HOVER_BORDA,
    HOVER_FLAVIO,
    HOVER_FUNDO,
    HOVER_LULA,
    HOVER_TEXTO,
    RESULTADO_FINAL,
    resultado_totais,
)
from .metrics import (
    COLUNAS_TIPO,
    classificar_pesquisas,
    eixo_intencao,
    eixo_simples,
)


def _layout(altura: int, **extra: Any) -> dict[str, Any]:
    """Layout comum: fundo transparente, texto em EB Garamond e caixas de hover quentes e opacas."""
    base: dict[str, Any] = {
        "height": altura,
        "font": {"family": FONTE, "size": 14, "color": COR_TEXTO},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "margin": {"l": 52, "r": 52, "t": 28, "b": 48},
        "showlegend": False,
        "hoverlabel": {
            "bgcolor": HOVER_FUNDO,
            "bordercolor": HOVER_BORDA,
            "font": {"family": FONTE, "color": HOVER_TEXTO, "size": 15},
            "align": "left",
        },
    }
    return base | extra


def travar_zoom(fig: go.Figure) -> go.Figure:
    """Nenhum gráfico tem zoom, arraste ou linha-guia: a interação é só pelo balão de informações."""
    fig.update_xaxes(fixedrange=True, showspikes=False)
    fig.update_yaxes(fixedrange=True, showspikes=False)
    fig.update_layout(dragmode=False)
    return fig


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


def _n_texto(n: int, unico: bool, curto: bool) -> str:
    """ "14 institutos" no gráfico geral; "2 pesquisas" quando o filtro é um instituto só."""
    if unico:
        return f"{n} pesq." if curto else f"{n} {'pesquisa' if n == 1 else 'pesquisas'}"
    return f"{n} inst." if curto else f"{n} institutos"


def _linha_geral(nome: str, rotulos: list[str], valores: list[float], cor: str) -> go.Scatter:
    """Linha pontilhada e discreta com a média geral, para comparar com um instituto filtrado."""
    return go.Scatter(
        x=rotulos,
        y=[None if pd.isna(v) else float(v) for v in valores],
        name=nome,
        mode="lines",
        line={"color": cor, "width": 1.6, "dash": "dot"},
        opacity=0.55,
        connectgaps=True,
        hovertemplate=f"{nome}: %{{y:.1f}}%<extra></extra>",
    )


def _valores_geral(med: pd.DataFrame, comparar: pd.DataFrame, coluna: str) -> list[float]:
    """Valor da média geral em cada período mostrado em `med` (mesma ordem)."""
    geral = comparar.set_index("mes")[coluna]
    return [float(geral.get(m, float("nan"))) for m in med["mes"]]


def _eixo_periodos(fig: go.Figure, med: pd.DataFrame, coluna_n: str, unico: bool = False) -> None:
    """Nome completo do período e nº de institutos no eixo (o balão usa o mesmo texto) e régua entre os períodos."""
    n = len(med)
    textos = [f"{r.mes_nome}<br>{_n_texto(getattr(r, coluna_n), unico, True)}" for r in med.itertuples()]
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


def _caixa(titulo: str, partes: list[tuple[str, float, str]], *, y: float, xshift: float = 0) -> dict[str, Any]:
    """Caixinha no canto do gráfico: título e, abaixo, "Lula x% × Flávio y%" (ou com o nulo no meio)."""
    corpo = "  ×  ".join(f'<span style="color:{cor}"><b>{nome} {valor:.1f}%</b></span>' for nome, valor, cor in partes)
    return {
        "text": f"{titulo}<br>{corpo}",
        "xref": "paper",
        "yref": "paper",
        "x": 1,
        "y": y,
        "xanchor": "right",
        "yanchor": "bottom",
        "xshift": xshift,
        "showarrow": False,
        "align": "right",
        "bgcolor": HOVER_FUNDO,
        "bordercolor": HOVER_BORDA,
        "borderwidth": 1,
        "borderpad": 6,
        "font": {"family": FONTE, "size": 13, "color": HOVER_TEXTO},
    }


def _caixas_intencao(titulo: str, lula: float, flavio: float, nulo: float | None, *, y: float) -> list[dict[str, Any]]:
    """Par de caixinhas: o resultado oficial (à esquerda) e o último período do gráfico (à direita).

    Sem `nulo` o gráfico é de votos válidos; com `nulo`, de votos totais (e o oficial também vira totais).
    """
    r = RESULTADO_FINAL
    totais = nulo is not None
    c_l, c_f, c_n = HOVER_LULA, HOVER_FLAVIO, HOVER_TEXTO
    if totais:
        o = resultado_totais()
        oficial = [("Lula", o["lula"], c_l), ("Nulo/Branco", o["nulo"], c_n), ("Flávio", o["flavio"], c_f)]
        atual = [("Lula", lula, c_l), ("Nulo/Branco/NS", nulo, c_n), ("Flávio", flavio, c_f)]
        tipo = "Votos totais"
    else:
        oficial = [("Lula", r["lula"], c_l), ("Flávio", r["flavio"], c_f)]
        atual = [("Lula", lula, c_l), ("Flávio", flavio, c_f)]
        tipo = "Votos válidos"
    texto_atual = f"{tipo} · {titulo}  " + "  ×  ".join(f"{n} {v:.1f}%" for n, v, _ in atual)
    # desloca para a esquerda a largura estimada da caixinha da direita (+ um respiro)
    largura = len(texto_atual) * 3.6 + 30
    return [
        _caixa(f"<b>{tipo}</b> · {titulo}", atual, y=y),
        _caixa(f"<b>Resultado final</b> · 2º turno ({r['data']:%d/%m})", oficial, y=y, xshift=-largura),
    ]


def _rgba(hexa: str, alfa: float) -> str:
    """'#c8453a' -> 'rgba(200, 69, 58, alfa)' (área suave sob a linha)."""
    r, g, b = (int(hexa[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r}, {g}, {b}, {alfa})"


def _serie(
    nome: str,
    x: list[str],
    y: pd.Series | list[float],
    cor: str,
    posicoes: list[str] | str,
    *,
    tracejado: bool = False,
    com_texto: bool = True,
    area: bool = True,
) -> go.Scatter:
    valores = [None if pd.isna(v) else float(v) for v in y]
    return go.Scatter(
        x=x,
        y=valores,
        name=nome,
        mode="lines+markers+text" if com_texto else "lines+markers",
        text=[f"{v:.1f}" if v is not None else "" for v in valores],
        textposition=posicoes,
        textfont={"color": cor, "size": 13},
        line={"color": cor, "width": 1.4 if tracejado else 2, "dash": "dash" if tracejado else "solid"},
        marker={"size": 6 if tracejado else 8, "color": COR_FUNDO_PONTO, "line": {"color": cor, "width": 2}},
        fill="tozeroy" if area and not tracejado else None,  # área suave sob a linha, como no site de referência
        fillcolor=_rgba(cor, 0.10) if area and not tracejado else None,
        connectgaps=True,
        hovertemplate=f"{nome}: %{{y:.1f}}%<extra></extra>",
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
def _geral_como(modo: str, med: pd.DataFrame, comparar: pd.DataFrame | None) -> tuple[list[float], list[float]]:
    """Linhas da média geral (para um instituto filtrado) no mesmo modo do gráfico: válidos ou totais."""
    if comparar is None:
        return [], []
    g_l, g_f = _valores_geral(med, comparar, "lula"), _valores_geral(med, comparar, "flavio")
    return (g_l, g_f) if modo == "totais" else _validos(g_l, g_f)


def grafico_intencao_mensal(
    med: pd.DataFrame, *, unico: bool = False, comparar: pd.DataFrame | None = None, modo: str = "validos"
) -> go.Figure | None:
    """Intenção de voto por período, em votos válidos ou em votos totais.

    - `modo="validos"`: Lula e Flávio como parcela dos válidos (soma 100); sem a linha de nulos.
    - `modo="totais"`: Lula e Flávio no eixo esquerdo (ampliado) e Nulo/Branco/NS no direito, mais embaixo.
      Quem só divulgou votos válidos já deve ter sido tirado de `med` (ver `metrics.medias_totais`).

    `unico`: o gráfico é de um instituto só (os rótulos falam em pesquisas, não em institutos).
    `comparar`: médias gerais (mesmo modo e formato de `med`), desenhadas como linhas pontilhadas.
    Devolve None quando nenhum período tem dado.
    """
    totais = modo == "totais"
    if not med["lula"].notna().any():
        return None
    if totais:
        serie_l, serie_f = med["lula"], med["flavio"]
    else:
        v_l, v_f = _validos(med["lula"], med["flavio"])
        serie_l, serie_f = pd.Series(v_l, index=med.index), pd.Series(v_f, index=med.index)
    ger_l, ger_f = _geral_como(modo, med, comparar)
    voto = pd.concat([serie_l, serie_f, pd.Series(ger_l + ger_f, dtype=float)]).dropna()
    eixo = eixo_intencao(voto, med["nulo"].dropna()) if totais else eixo_simples(voto)
    n_col = "n" if unico else "n_intencao"
    rotulos = [f"{r.mes_nome}<br>{_n_texto(getattr(r, n_col), unico, False)}" for r in med.itertuples()]
    pos_l, pos_f = _posicoes(serie_l, serie_f)

    fig = make_subplots(specs=[[{"secondary_y": True}]]) if totais else go.Figure()
    sec = {"secondary_y": False} if totais else {}
    fig.add_trace(_serie("Lula", rotulos, serie_l, COR_LULA, pos_l), **sec)
    fig.add_trace(_serie("Flávio", rotulos, serie_f, COR_FLAVIO, pos_f), **sec)
    if totais:
        fig.add_trace(
            _serie("Nulo/Branco/NS", rotulos, med["nulo"], COR_NULO, "bottom center", tracejado=True),
            secondary_y=True,
        )
    if comparar is not None:
        fig.add_trace(_linha_geral("Lula (média geral)", rotulos, ger_l, COR_LULA), **sec)
        fig.add_trace(_linha_geral("Flávio (média geral)", rotulos, ger_f, COR_FLAVIO), **sec)
    k = max(i for i, v in enumerate(serie_l) if not pd.isna(v))  # último período COM intenção de voto
    nulo_k = float(med.iloc[k]["nulo"]) if totais else None
    caixas = _caixas_intencao(
        str(med.iloc[k]["mes_nome"]), float(serie_l.iloc[k]), float(serie_f.iloc[k]), nulo_k, y=1.02
    )
    fig.update_layout(
        **_layout(380, hovermode="x unified", margin={"l": 52, "r": 52, "t": 64, "b": 56}, annotations=caixas)
    )
    fig.update_xaxes(type="category", showgrid=False, tickangle=0)
    _eixo_periodos(fig, med, n_col, unico)
    eixo_y = {"range": [eixo.y_min, eixo.y_max], "dtick": eixo.passo, "ticksuffix": "%", "gridcolor": COR_GRADE}
    if totais:
        fig.update_yaxes(**eixo_y, zeroline=False, secondary_y=False)
        fig.update_yaxes(
            range=[0, eixo.y2_max],
            tickvals=list(eixo.y2_ticks),
            ticktext=[f"{t}%" for t in eixo.y2_ticks],  # com tickvals o Plotly ignora o ticksuffix: o texto vai pronto
            showgrid=False,
            zeroline=False,
            secondary_y=True,
        )
    else:
        fig.update_yaxes(**eixo_y, zeroline=False)
        fig.add_hline(y=50, line={"color": COR_REGUA, "width": 1, "dash": "dot"})  # maioria dos válidos
    return travar_zoom(fig)


def grafico_rejeicao_mensal(
    med: pd.DataFrame, *, unico: bool = False, comparar: pd.DataFrame | None = None
) -> go.Figure:
    ger_l = _valores_geral(med, comparar, "rej_lula") if comparar is not None else []
    ger_f = _valores_geral(med, comparar, "rej_flavio") if comparar is not None else []
    eixo = eixo_simples(pd.concat([med["rej_lula"], med["rej_flavio"], pd.Series(ger_l + ger_f, dtype=float)]).dropna())
    n_col = "n" if unico else "n_rejeicao"
    rotulos = [f"{r.mes_nome}<br>{_n_texto(getattr(r, n_col), unico, False)}" for r in med.itertuples()]
    pos_l, pos_f = _posicoes(med["rej_lula"], med["rej_flavio"])

    fig = go.Figure()
    fig.add_trace(_serie("Rejeição Lula", rotulos, med["rej_lula"], COR_LULA, pos_l))
    fig.add_trace(_serie("Rejeição Flávio", rotulos, med["rej_flavio"], COR_FLAVIO, pos_f))
    if comparar is not None:
        fig.add_trace(_linha_geral("Rejeição Lula (média geral)", rotulos, ger_l, COR_LULA))
        fig.add_trace(_linha_geral("Rejeição Flávio (média geral)", rotulos, ger_f, COR_FLAVIO))
    fig.update_layout(**_layout(380, hovermode="x unified", margin={"l": 52, "r": 52, "t": 28, "b": 56}))
    fig.update_xaxes(type="category", showgrid=False, tickangle=0)
    _eixo_periodos(fig, med, n_col, unico)
    fig.update_yaxes(
        range=[eixo.y_min, eixo.y_max],
        dtick=eixo.passo,
        ticksuffix="%",
        gridcolor=COR_GRADE,
        zeroline=False,
    )
    return travar_zoom(fig)


# ---------------------------------------------------------------------------
# Placar (visão "todos os períodos"): linha do tempo de pontos
# ---------------------------------------------------------------------------
def grafico_placar_pontos(df: pd.DataFrame, tipo: str) -> go.Figure | None:
    """Um ponto por pesquisa: data no eixo x e diferença Lula − Flávio (p.p.) no eixo y.

    A cor segue `classificar` (vermelho: Lula à frente; cinza: empate técnico; azul: Flávio à frente) e a
    barra vertical de cada ponto é a margem de erro da própria pesquisa. A faixa cinza marca a margem de
    erro mais comum (mediana) como referência. Devolve None quando não há pesquisa para mostrar.
    """
    col_l, col_f = COLUNAS_TIPO[tipo]
    d = df[df[col_l].notna() & df[col_f].notna()]
    if d.empty:
        return None
    classes = classificar_pesquisas(d, tipo)  # type: ignore[arg-type]
    dif = (d[col_l] - d[col_f]).round(6)
    nomes = {
        "intencao": ("Lula à frente", "Flávio à frente", "Lula", "Flávio"),
        "rejeicao": ("Lula mais rejeitado", "Flávio mais rejeitado", "Rejeição Lula", "Rejeição Flávio"),
    }[tipo]
    estilos = (
        ("lula", nomes[0], COR_PLACAR_LULA),
        ("empate", "Empate técnico", COR_PLACAR_EMPATE),
        ("flavio", nomes[1], COR_PLACAR_FLAVIO),
    )
    fig = go.Figure()
    faixa = float(d["margem_erro"].median())
    fig.add_hrect(y0=-faixa, y1=faixa, fillcolor="rgba(245, 240, 232, 0.06)", line_width=0, layer="below")
    fig.add_hline(y=0, line={"color": COR_REGUA, "width": 1})
    for chave, nome, cor in estilos:
        m = classes == chave
        sub = d[m]
        fig.add_trace(
            go.Scatter(
                x=sub["data"],
                y=dif[m],
                name=nome,
                mode="markers",
                marker={"size": 9, "color": cor, "line": {"color": COR_FUNDO_PONTO, "width": 1}},
                error_y={"type": "data", "array": sub["margem_erro"], "thickness": 1, "width": 0, "color": cor},
                customdata=list(zip(sub["instituto"], sub[col_l], sub[col_f], sub["margem_erro"], strict=True)),
                hovertemplate=(
                    "%{customdata[0]} · %{x|%d/%m}<br>"
                    f"{nomes[2]} %{{customdata[1]:.1f}}% × {nomes[3]} %{{customdata[2]:.1f}}%<br>"
                    "Diferença %{y:+.1f} p.p. · margem ±%{customdata[3]:g} p.p.<extra></extra>"
                ),
            )
        )
    fig.update_layout(
        **_layout(
            360,
            showlegend=True,
            legend={
                "orientation": "h",
                "y": 1.0,
                "yanchor": "bottom",
                "x": 0,
                "font": {"family": FONTE_ROTULO, "size": 12},
                "itemclick": False,  # legenda estática: clicar nela não esconde nenhuma série
                "itemdoubleclick": False,
            },
            margin={"l": 52, "r": 20, "t": 40, "b": 40},
            hovermode="closest",
        )
    )
    fig.update_xaxes(showgrid=False, tickformat="%d/%m", ticks="", tickfont={"size": 13})
    fig.update_yaxes(
        showgrid=True,
        gridcolor=COR_GRADE,
        zeroline=False,
        ticksuffix=" p.p.",
        tickfont={"size": 13},
        title={"text": f"{nomes[2]} − {nomes[3]}", "font": {"size": 11}},
    )
    return travar_zoom(fig)


# ---------------------------------------------------------------------------
# Erro das últimas pesquisas em relação ao resultado oficial
# ---------------------------------------------------------------------------
def _rotulo_sentido(texto: str, cor: str, x: float, ancora: str) -> dict[str, Any]:
    """Legenda em destaque (negrito, colorida, em caixa) do que cada lado do gráfico de erro significa."""
    return {
        "text": f"<b>{texto}</b>",
        "x": x,
        "xref": "paper",
        "y": 1.0,
        "yref": "paper",
        "xanchor": ancora,
        "yanchor": "bottom",
        "yshift": 26,
        "align": ancora,
        "showarrow": False,
        "font": {"family": FONTE, "size": 15, "color": cor},
        "bgcolor": HOVER_FUNDO,
        "bordercolor": cor,
        "borderwidth": 1,
        "borderpad": 5,
    }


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
            marker={"color": cores, "line": {"color": COR_BORDA_BARRA, "width": 1}},
            text=[f"{e:+.1f}" for e in erros["erro"]],
            textposition="outside",
            textfont={"size": 13},
            cliponaxis=False,
            customdata=detalhes,
            hovertemplate="%{customdata}<extra></extra>",
        )
    )
    limite = max(1.0, float(erros["erro"].abs().max())) + 1.2
    fig.add_vline(x=0, line={"color": COR_REGUA, "width": 1.5})
    fig.add_vline(x=media, line={"color": COR_MEDIA, "width": 1.2, "dash": "dot"})
    fig.update_layout(
        **_layout(
            96 + 27 * len(erros),
            bargap=0.35,
            showlegend=False,
            margin={"l": 140, "r": 40, "t": 96, "b": 44},
            annotations=[
                {
                    "text": f"média {media:+.1f}",
                    "x": media,
                    "xref": "x",
                    "y": 1.0,
                    "yref": "paper",
                    "yanchor": "bottom",
                    "yshift": 4,
                    "showarrow": False,
                    "font": {"size": 11},
                },
                _rotulo_sentido("◀ Deu menos votos<br>a Lula que as urnas", COR_FLAVIO, 0, "left"),
                _rotulo_sentido("Deu mais votos ▶<br>a Lula que as urnas", COR_LULA, 1, "right"),
            ],
        )
    )
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont={"size": 14}, automargin=True)
    fig.update_xaxes(
        range=[-limite, limite],
        zeroline=False,
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.14)",
        ticksuffix=" p.p.",
        tickfont={"size": 13},
    )
    return travar_zoom(fig)


# ---------------------------------------------------------------------------
# Institutos
# ---------------------------------------------------------------------------
def lista_institutos(df: pd.DataFrame) -> list[str]:
    return sorted(df["instituto"].unique(), key=str.casefold)
