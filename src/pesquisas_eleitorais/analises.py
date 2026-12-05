"""Análises extras do dashboard: cenários "e se?", mapa de calor, mudanças, ranking e destaques.

Tudo é calculado aqui, em Python; o navegador só exibe o que sai pronto deste módulo.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go

from .charts import (
    COR_FLAVIO,
    COR_GRADE,
    COR_LULA,
    _layout,
)
from .config import DATA_1_TURNO, PERIODOS_GERAIS_NOME, RESULTADO_FINAL
from .metrics import _ultima_pesquisa_por_instituto, media_meio_para_cima, placar_periodos

# ---------------------------------------------------------------------------
# Votos válidos
# ---------------------------------------------------------------------------


def validos_lula(lula: float, flavio: float) -> float:
    """Parcela de Lula nos votos válidos (Lula ÷ Lula + Flávio), em %."""
    return lula / (lula + flavio) * 100


def _arredonda(valor: float) -> float:
    return media_meio_para_cima([valor])


def com_intencao(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["lula"].notna() & df["flavio"].notna()]


# ---------------------------------------------------------------------------
# Simulador "e se?"
# ---------------------------------------------------------------------------
INCLUSOES = {
    "todos": "Todos os institutos",
    "amostra": "Só amostras maiores (margem até 2 p.p.)",
    "rejeicao": "Só quem divulgou rejeição no período",
}
PESOS = {
    "simples": "Média simples",
    "raiz": "Peso por √n (1 ÷ margem de erro)",
    "n": "Peso por n (1 ÷ margem de erro²)",
}
MARGEM_AMOSTRA_GRANDE = 2.0


def _cenario(g: pd.DataFrame, inclusao: str, peso: str) -> dict[str, Any] | None:
    """Média dos institutos escolhidos num período (uma pesquisa por instituto, a mais recente)."""
    ultimas = _ultima_pesquisa_por_instituto(g)
    ultimas = ultimas[ultimas["lula"].notna()]
    if inclusao == "amostra":
        ultimas = ultimas[ultimas["margem_erro"] <= MARGEM_AMOSTRA_GRANDE]
    elif inclusao == "rejeicao":
        ultimas = ultimas[ultimas["instituto"].isin(g.loc[g["rej_lula"].notna(), "instituto"])]
    if ultimas.empty:
        return None
    w = {"simples": 1.0, "raiz": 1 / ultimas["margem_erro"], "n": 1 / ultimas["margem_erro"] ** 2}[peso]
    w = pd.Series(w, index=ultimas.index, dtype=float)
    med = {c: _arredonda(float((ultimas[c] * w).sum() / w.sum())) for c in ("lula", "flavio", "nulo")}
    v_l = validos_lula(med["lula"], med["flavio"])
    return {
        "inclusao": inclusao,
        "peso": peso,
        "n": int(len(ultimas)),
        **med,
        "validos_lula": _arredonda(v_l),
        "validos_flavio": _arredonda(100 - v_l),
        "erro": _arredonda(v_l - RESULTADO_FINAL["lula"]),
    }


def simulador(df: pd.DataFrame, periodos: list[str]) -> dict[str, list[dict[str, Any]]]:
    """Os 9 cenários (3 escolhas de institutos × 3 de peso) para cada período."""
    out = {}
    for p in periodos:
        g = df[df["periodo"] == p]
        cenarios = [_cenario(g, i, w) for i in INCLUSOES for w in PESOS]
        out[p] = [c for c in cenarios if c is not None]
    return out


# ---------------------------------------------------------------------------
# Mapa de calor: instituto × período
# ---------------------------------------------------------------------------
PERIODOS_CALOR = ("Set", "Dom1", "Dom2", "Dom3", "Dom4")


def tabela_calor(df: pd.DataFrame) -> pd.DataFrame:
    """Diferença Flávio − Lula (pontos, em votos válidos) da última pesquisa de cada instituto por período."""
    d = com_intencao(df[df["periodo"].isin(PERIODOS_CALOR)])
    ult = d.sort_values(["data", "ord"]).groupby(["instituto", "periodo"]).tail(1).copy()
    ult["dif"] = ult["flavio"] / (ult["lula"] + ult["flavio"]) * 200 - 100
    p = ult.pivot(index="instituto", columns="periodo", values="dif").reindex(columns=list(PERIODOS_CALOR))
    ordem = p.apply(lambda linha: linha.dropna().iloc[-1], axis=1).sort_values()
    return p.loc[ordem.index]


def grafico_calor(tabela: pd.DataFrame) -> go.Figure:
    limite = float(max(2.0, tabela.abs().max().max()))
    colunas = [PERIODOS_GERAIS_NOME[c] for c in tabela.columns]
    textos = [[("" if pd.isna(v) else f"{v:+.1f}") for v in linha] for linha in tabela.to_numpy()]
    fig = go.Figure(
        go.Heatmap(
            z=tabela.to_numpy(),
            x=colunas,
            y=list(tabela.index),
            zmin=-limite,
            zmax=limite,
            colorscale=[[0, "#c52828"], [0.5, "#1c2430"], [1, "#2b64e6"]],
            text=textos,
            texttemplate="%{text}",
            textfont={"size": 11, "color": "#f1f5f9"},
            xgap=3,
            ygap=3,
            hoverongaps=False,
            hovertemplate="%{y}<br>%{x}<br>Flávio − Lula: %{z:+.1f} p.p. (votos válidos)<extra></extra>",
            colorbar={"title": {"text": "Flávio − Lula (p.p.)"}, "thickness": 12, "len": 0.8, "ticks": ""},
        )
    )
    fig.update_layout(**_layout(70 + 30 * len(tabela), margin={"l": 140, "r": 20, "t": 20, "b": 60}))
    fig.update_xaxes(side="bottom", showgrid=False, ticks="", tickfont={"size": 11})
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont={"size": 12}, automargin=True)
    return fig


# ---------------------------------------------------------------------------
# Quem mais mudou
# ---------------------------------------------------------------------------
def mudanca(df: pd.DataFrame, de: str = "Dom1", ate: str = "Dom4") -> pd.DataFrame:
    """Variação da parcela de Flávio nos votos válidos entre dois períodos, por instituto."""
    d = com_intencao(df)

    def fatia(p: str) -> pd.Series:
        u = _ultima_pesquisa_por_instituto(d[d["periodo"] == p])
        return (100 - u.apply(lambda r: validos_lula(r["lula"], r["flavio"]), axis=1)).set_axis(u["instituto"])

    a, b = fatia(de), fatia(ate)
    comum = a.index.intersection(b.index)
    out = pd.DataFrame({"inicio": a[comum], "fim": b[comum]})
    out["variacao"] = out["fim"] - out["inicio"]
    return out.sort_values("variacao", ascending=False)


def grafico_mudanca(m: pd.DataFrame) -> go.Figure:
    cores = [COR_FLAVIO if v >= 0 else COR_LULA for v in m["variacao"]]
    detalhes = [
        f"<b>{i}</b><br>Flávio nos válidos: {r.inicio:.1f}% → {r.fim:.1f}%<br>Variação: {r.variacao:+.1f} p.p."
        for i, r in m.iterrows()
    ]
    fig = go.Figure(
        go.Bar(
            y=list(m.index),
            x=m["variacao"],
            orientation="h",
            marker={"color": cores, "line": {"color": "rgba(255,255,255,0.34)", "width": 1}},
            text=[f"{v:+.1f}" for v in m["variacao"]],
            textposition="outside",
            cliponaxis=False,
            customdata=detalhes,
            hovertemplate="%{customdata}<extra></extra>",
        )
    )
    limite = float(max(1.0, m["variacao"].abs().max())) + 1.2
    fig.add_vline(x=0, line={"color": "rgba(148,163,184,0.45)", "width": 1.5})
    fig.update_layout(**_layout(90 + 27 * len(m), bargap=0.35, margin={"l": 140, "r": 40, "t": 24, "b": 44}))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont={"size": 12}, automargin=True)
    fig.update_xaxes(range=[-limite, limite], zeroline=False, gridcolor=COR_GRADE, ticksuffix=" p.p.")
    return fig


# ---------------------------------------------------------------------------
# Ranking: quem estava mais favorável a cada lado no 2º turno
# ---------------------------------------------------------------------------
def ranking(df: pd.DataFrame, n: int = 5) -> dict[str, list[dict[str, Any]]]:
    d = com_intencao(df[df["data"] > pd.Timestamp(DATA_1_TURNO)])
    u = _ultima_pesquisa_por_instituto(d).copy()
    u["v_lula"] = u.apply(lambda r: validos_lula(r["lula"], r["flavio"]), axis=1)

    def itens(x: pd.DataFrame, coluna: str) -> list[dict[str, Any]]:
        return [
            {"instituto": r["instituto"], "validos": _arredonda(r[coluna]), "data": f"{r['data']:%d/%m}"}
            for _, r in x.head(n).iterrows()
        ]

    u["v_flavio"] = 100 - u["v_lula"]
    return {
        "lula": itens(u.sort_values("v_lula", ascending=False), "v_lula"),
        "flavio": itens(u.sort_values("v_flavio", ascending=False), "v_flavio"),
    }


# ---------------------------------------------------------------------------
# Cartão principal e destaques em texto
# ---------------------------------------------------------------------------
def _recorte(med: pd.DataFrame, ate: str, ordem: list[str]) -> pd.DataFrame:
    return med[[ordem.index(c) <= ordem.index(ate) for c in med["mes"]]].reset_index(drop=True)


def cartao_principal(med: pd.DataFrame, ate: str, ordem: list[str], unico: bool) -> dict[str, Any] | None:
    """Parcela de cada candidato nos votos válidos no último período com intenção, até `ate`."""
    r = _recorte(med, ate, ordem)
    r = r[r["lula"].notna()]
    if r.empty:
        return None
    u = r.iloc[-1]
    v_l = validos_lula(u["lula"], u["flavio"])
    return {
        "titulo": f"{u['mes_nome']}",
        "origem": "pesquisa mais recente do instituto" if unico else f"média de {int(u['n_intencao'])} institutos",
        "validos_lula": _arredonda(v_l),
        "validos_flavio": _arredonda(100 - v_l),
        "oficial_lula": RESULTADO_FINAL["lula"],
        "oficial_flavio": RESULTADO_FINAL["flavio"],
        "diferenca": _arredonda(v_l - RESULTADO_FINAL["lula"]),
    }


def _fmt(v: float) -> str:
    return f"{v:.1f}"


def destaques(
    d: pd.DataFrame, med: pd.DataFrame, med_geral: pd.DataFrame, ate: str, ordem: list[str], instituto: str | None
) -> list[dict[str, str]]:
    """Frases-resumo do período (até `ate`), no estilo "desafios respondidos" do vídeo."""
    r = _recorte(med, ate, ordem)
    com_voto = r[r["lula"].notna()]
    if com_voto.empty:
        return []
    u = com_voto.iloc[-1]
    p = u["mes"]
    nome = u["mes_nome"]
    v_l = validos_lula(u["lula"], u["flavio"])
    itens: list[dict[str, str]] = []

    if instituto is None:
        pl = placar_periodos(d, "intencao")
        pl = pl[pl["mes"] == p].iloc[0]
        itens.append(
            {
                "titulo": "Placar do período",
                "texto": f"{nome}: Lula à frente em {pl['lula']}, Flávio à frente em {pl['flavio']} e "
                f"{pl['empate']} em empate técnico, de {pl['total']} pesquisas (fora da margem de erro).",
            }
        )
        oficial = (
            f" O resultado oficial foi Lula {_fmt(RESULTADO_FINAL['lula'])}% × "
            f"Flávio {_fmt(RESULTADO_FINAL['flavio'])}%."
            if p.startswith("Dom")
            else ""
        )
        itens.append(
            {
                "titulo": "Votos válidos",
                "texto": f"Média de {int(u['n_intencao'])} institutos: Lula {_fmt(_arredonda(v_l))}% × "
                f"Flávio {_fmt(_arredonda(100 - v_l))}%.{oficial}",
            }
        )
        ant = com_voto.iloc[:-1]
        if not ant.empty:
            a = ant.iloc[-1]
            itens.append(
                {
                    "titulo": "Variação",
                    "texto": f"Desde {a['mes_nome']}, Lula {u['lula'] - a['lula']:+.1f} p.p. e "
                    f"Flávio {u['flavio'] - a['flavio']:+.1f} p.p. (média dos institutos de cada período).",
                }
            )
        rej = r[r["rej_lula"].notna()]
        if not rej.empty:
            x = rej.iloc[-1]
            quem = "Lula" if x["rej_lula"] > x["rej_flavio"] else "Flávio"
            quem = "Os dois empatam" if x["rej_lula"] == x["rej_flavio"] else f"{quem} é mais rejeitado"
            itens.append(
                {
                    "titulo": "Rejeição",
                    "texto": f"{x['mes_nome']}: Lula {_fmt(x['rej_lula'])}% × Flávio {_fmt(x['rej_flavio'])}% "
                    f"({int(x['n_rejeicao'])} institutos). {quem}.",
                }
            )
        g = com_intencao(d[d["periodo"] == p])
        ult = _ultima_pesquisa_por_instituto(g).copy()
        ult["v_l"] = ult.apply(lambda x: validos_lula(x["lula"], x["flavio"]), axis=1)
        if len(ult) >= 2:
            mais_l, mais_f = ult.loc[ult["v_l"].idxmax()], ult.loc[ult["v_l"].idxmin()]
            itens.append(
                {
                    "titulo": "Extremos",
                    "texto": f"Mais favorável a Lula: {mais_l['instituto']} "
                    f"({_fmt(_arredonda(mais_l['v_l']))}% nos válidos). "
                    f"Mais favorável a Flávio: {mais_f['instituto']} ({_fmt(_arredonda(100 - mais_f['v_l']))}%).",
                }
            )
    else:
        ult = _ultima_pesquisa_por_instituto(com_intencao(d[d["periodo"] == p])).iloc[-1]
        itens.append(
            {
                "titulo": "Última pesquisa",
                "texto": f"{instituto}, {ult['data']:%d/%m} ({nome}): Lula {_fmt(ult['lula'])}% × Flávio "
                f"{_fmt(ult['flavio'])}% (nulo/NS {_fmt(ult['nulo'])}%), margem de ±{ult['margem_erro']:g} p.p.",
            }
        )
        geral = med_geral[med_geral["mes"] == p]
        txt = f"Nos votos válidos: Lula {_fmt(_arredonda(v_l))}% × Flávio {_fmt(_arredonda(100 - v_l))}%."
        if not geral.empty and pd.notna(geral.iloc[0]["lula"]):
            g0 = geral.iloc[0]
            dif = (100 - v_l) - (100 - validos_lula(g0["lula"], g0["flavio"]))
            txt += f" Em relação à média geral do período, {dif:+.1f} p.p. para Flávio."
        itens.append({"titulo": "Votos válidos", "texto": txt})
        rej = r[r["rej_lula"].notna()]
        itens.append(
            {
                "titulo": "Rejeição",
                "texto": (
                    f"{rej.iloc[-1]['mes_nome']}: Lula {_fmt(rej.iloc[-1]['rej_lula'])}% × Flávio "
                    f"{_fmt(rej.iloc[-1]['rej_flavio'])}%."
                    if not rej.empty
                    else "Este instituto não divulgou rejeição até este período."
                ),
            }
        )
    return itens
