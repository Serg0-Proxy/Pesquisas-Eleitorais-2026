"""Análises extras do dashboard: cenários "e se?", mapa de calor, mudanças, ranking e destaques.

Tudo é calculado aqui, em Python; o navegador só exibe o que sai pronto deste módulo.
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
import plotly.graph_objects as go

from .charts import _layout, travar_zoom
from .config import (
    COR_BORDA_BARRA,
    COR_CALOR_MEIO,
    COR_FLAVIO,
    COR_GRADE,
    COR_LULA,
    COR_REGUA,
    DATA_1_TURNO,
    FONTE,
    HOVER_TEXTO,
    PERIODOS_GERAIS,
    PERIODOS_GERAIS_NOME,
    RESULTADO_FINAL,
    resultado_totais,
)
from .metrics import _ultima_pesquisa_por_instituto, media_meio_para_cima, placar_periodos, totais_periodo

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
PESOS_INFO = {
    "simples": "Todos os institutos contam igual, seja qual for o tamanho da amostra.",
    "raiz": "Quem tem margem de erro menor (amostra maior) pesa mais. Peso = 1 ÷ margem de erro, "
    "proporcional a √n (n = tamanho da amostra).",
    "n": "Efeito mais forte do tamanho da amostra. Peso = 1 ÷ margem de erro², proporcional a n: uma pesquisa "
    "com margem de 1 p.p. pesa 4 vezes uma de 2 p.p.",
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
        "n": len(ultimas),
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


def tabela_calor(df: pd.DataFrame, periodos: tuple[str, ...] = PERIODOS_CALOR) -> pd.DataFrame:
    """Diferença Flávio − Lula (pontos, em votos válidos) da última pesquisa de cada instituto por período."""
    d = com_intencao(df[df["periodo"].isin(periodos)])
    ult = d.sort_values(["data", "ord"]).groupby(["instituto", "periodo"]).tail(1).copy()
    ult["dif"] = ult["flavio"] / (ult["lula"] + ult["flavio"]) * 200 - 100
    p = ult.pivot(index="instituto", columns="periodo", values="dif").reindex(columns=list(periodos))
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
            colorscale=[[0, COR_LULA], [0.5, COR_CALOR_MEIO], [1, COR_FLAVIO]],
            text=textos,
            texttemplate="%{text}",
            textfont={"family": FONTE, "size": 13, "color": HOVER_TEXTO},
            xgap=3,
            ygap=3,
            hoverongaps=False,
            hovertemplate="%{y}<br>%{x}<br>Flávio − Lula: %{z:+.1f} p.p. (votos válidos)<extra></extra>",
            colorbar={"title": {"text": "Flávio − Lula (p.p.)"}, "thickness": 12, "len": 0.8, "ticks": ""},
        )
    )
    fig.update_layout(**_layout(70 + 30 * len(tabela), margin={"l": 140, "r": 20, "t": 20, "b": 60}))
    fig.update_xaxes(side="bottom", showgrid=False, ticks="", tickfont={"size": 13})
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont={"size": 14}, automargin=True)
    return travar_zoom(fig)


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
            marker={"color": cores, "line": {"color": COR_BORDA_BARRA, "width": 1}},
            text=[f"{v:+.1f}" for v in m["variacao"]],
            textposition="outside",
            textfont={"size": 13},
            cliponaxis=False,
            customdata=detalhes,
            hovertemplate="%{customdata}<extra></extra>",
        )
    )
    limite = float(max(1.0, m["variacao"].abs().max())) + 1.2
    fig.add_vline(x=0, line={"color": COR_REGUA, "width": 1.5})
    fig.update_layout(**_layout(90 + 27 * len(m), bargap=0.35, margin={"l": 140, "r": 40, "t": 24, "b": 44}))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont={"size": 14}, automargin=True)
    fig.update_xaxes(range=[-limite, limite], zeroline=False, gridcolor=COR_GRADE, ticksuffix=" p.p.")
    return travar_zoom(fig)


# ---------------------------------------------------------------------------
# Escolha de períodos (mapa de calor e "quem mais mudou")
# ---------------------------------------------------------------------------
def periodos_com_intencao(df: pd.DataFrame) -> list[str]:
    """Períodos (em ordem) que têm ao menos uma pesquisa com intenção de voto."""
    d = com_intencao(df)
    return sorted(d["periodo"].unique(), key=PERIODOS_GERAIS.index)


def pares_de_periodos(periodos: list[str]) -> list[tuple[str, str]]:
    """Todos os pares (início, fim) com o início estritamente antes do fim."""
    return [(a, b) for i, a in enumerate(periodos) for b in periodos[i + 1 :]]


def _json(fig: go.Figure | None) -> dict[str, Any] | None:
    return None if fig is None else json.loads(fig.to_json())


def figuras_por_periodo(df: pd.DataFrame) -> dict[str, Any]:
    """Mapa de calor e "quem mais mudou" de cada par de períodos, já desenhados (chave "inicio|fim").

    O período inicial é sempre anterior ao final. Sem nenhum instituto em comum (mudança) a figura é None.
    """
    periodos = periodos_com_intencao(df)
    calor, muda = {}, {}
    for a, b in pares_de_periodos(periodos):
        faixa = tuple(periodos[periodos.index(a) : periodos.index(b) + 1])
        calor[f"{a}|{b}"] = _json(grafico_calor(tabela_calor(df, faixa)))
        m = mudanca(df, a, b)
        muda[f"{a}|{b}"] = None if m.empty else _json(grafico_mudanca(m))
    return {"periodos": periodos, "calor": calor, "mudanca": muda}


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


def _variacao(atual: float | None, anterior: float | None) -> float | None:
    """Diferença em p.p. (uma casa) entre dois valores, ou None quando falta algum."""
    if atual is None or anterior is None or pd.isna(atual) or pd.isna(anterior):
        return None
    return round(float(atual) - float(anterior), 1)


def _aviso_totais_cartao(t: dict[str, Any], unico: bool) -> str | None:
    """Texto do triângulo laranja: quando alguma pesquisa não traz votos além dos válidos."""
    if t["n"] == t["n_total"]:
        return None
    if unico or t["n"] == 0:
        return (
            "Esta pesquisa não traz votos além dos válidos."
            if unico
            else "Nenhum instituto deste período divulgou votos além dos válidos."
        )
    fora = t["n_total"] - t["n"]
    return (
        f"{fora} de {t['n_total']} institutos divulgaram só votos válidos e ficaram fora da média dos votos totais."
        if fora > 1
        else f"1 de {t['n_total']} institutos divulgou só votos válidos e ficou fora da média dos votos totais."
    )


def cartao_principal(
    med: pd.DataFrame, ate: str, ordem: list[str], unico: bool, d: pd.DataFrame
) -> dict[str, Any] | None:
    """Cartão principal: votos válidos e votos totais no último período com intenção, até `ate`.

    Cada candidato traz a variação (p.p.) em relação ao período anterior com dado. Os totais usam só os
    institutos que divulgaram nulo/branco/NS; se nenhum divulgou, os totais repetem os válidos (`iguais`).
    """
    r = _recorte(med, ate, ordem)
    r = r[r["lula"].notna()]
    if r.empty:
        return None
    u = r.iloc[-1]
    a = r.iloc[-2] if len(r) > 1 else None
    v_l = _arredonda(validos_lula(u["lula"], u["flavio"]))
    v_l_ant = None if a is None else _arredonda(validos_lula(a["lula"], a["flavio"]))
    tu = totais_periodo(d, u["mes"])
    ta = None if a is None else totais_periodo(d, a["mes"])
    iguais = tu["n"] == 0
    origem_validos = "pesquisa mais recente do instituto" if unico else f"média de {int(u['n_intencao'])} institutos"
    if iguais:
        totais = {"lula": v_l, "flavio": _arredonda(100 - v_l), "nulo": None}
        var_t = (_variacao(v_l, v_l_ant), _variacao(100 - v_l, None if v_l_ant is None else 100 - v_l_ant))
        origem_totais = origem_validos
    else:
        totais = {"lula": tu["lula"], "flavio": tu["flavio"], "nulo": tu["nulo"]}
        pode = ta is not None and ta["n"] > 0
        var_t = (
            _variacao(tu["lula"], ta["lula"] if pode else None),
            _variacao(tu["flavio"], ta["flavio"] if pode else None),
        )
        origem_totais = "pesquisa mais recente do instituto" if unico else f"média de {tu['n']} institutos"
    return {
        "titulo": f"{u['mes_nome']}",
        "validos": {
            "lula": v_l,
            "flavio": _arredonda(100 - v_l),
            "var_lula": _variacao(v_l, v_l_ant),
            "var_flavio": _variacao(100 - v_l, None if v_l_ant is None else 100 - v_l_ant),
            "origem": origem_validos,
        },
        "totais": totais | {"var_lula": var_t[0], "var_flavio": var_t[1], "origem": origem_totais},
        "aviso": _aviso_totais_cartao(tu, unico),
        "iguais": iguais,
        "oficial_lula": RESULTADO_FINAL["lula"],
        "oficial_flavio": RESULTADO_FINAL["flavio"],
        "oficial_totais": resultado_totais(),
    }


def _fmt(v: float) -> str:
    return f"{v:.1f}"


def destaques(
    d: pd.DataFrame, med: pd.DataFrame, med_geral: pd.DataFrame, ate: str, ordem: list[str], instituto: str | None
) -> list[dict[str, str]]:
    """Frases-resumo do período (até `ate`), em texto corrido."""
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
