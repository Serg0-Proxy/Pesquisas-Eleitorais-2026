"""Histórico dos 2ºs turnos presidenciais (1989 em diante): quanto as últimas pesquisas de cada eleição erraram.

Os dados vêm de `data/historico_eleicoes.csv` (resultado oficial e líder do 1º turno) e de `data/historico.csv`
(a última pesquisa de cada instituto antes do 2º turno). 2026 entra pelas pesquisas do próprio projeto.
Erro = parcela do vencedor nos votos válidos da pesquisa menos a do resultado oficial (p.p.).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go

from .charts import _layout, travar_zoom
from .config import COR_GRADE, COR_PLACAR_EMPATE, FONTE_ROTULO

COR_ERRARAM = "#d08a2e"
MIN_INSTITUTOS = 5  # abaixo disso o ano leva o aviso de "poucos institutos"


def carregar_historico(pasta: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lê (eleições, pesquisas) da pasta de dados."""
    eleicoes = pd.read_csv(pasta / "historico_eleicoes.csv")
    pesquisas = pd.read_csv(pasta / "historico.csv", dtype={"data": str})  # data pode ser só "AAAA-MM"
    return eleicoes, pesquisas


def erros_historicos(eleicoes: pd.DataFrame, pesquisas: pd.DataFrame, erros_2026: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por pesquisa: eleição, instituto, válidos do vencedor, erro (p.p.) e se apontava o vencedor."""
    oficial = eleicoes.set_index("ano")["vencedor_pct"]
    p = pesquisas.copy()
    p["validos"] = p["vencedor"] / (p["vencedor"] + p["perdedor"]) * 100
    p = p.rename(columns={"eleicao": "ano"})[["ano", "instituto", "validos"]]
    atual = erros_2026.assign(ano=2026).rename(columns={"validos_lula": "validos"})[["ano", "instituto", "validos"]]
    todas = pd.concat([p, atual], ignore_index=True)
    todas["erro"] = todas["validos"] - todas["ano"].map(oficial)
    todas["acertou"] = todas["validos"] > 50
    return todas


def resumo_historico(eleicoes: pd.DataFrame, erros: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por eleição, com contagens e erro médio das últimas pesquisas."""
    linhas = []
    for e in eleicoes.itertuples():
        d = erros[erros["ano"] == e.ano]
        n = len(d)
        linhas.append(
            {
                "ano": int(e.ano),
                "vencedor": e.vencedor,
                "perdedor": e.perdedor,
                "oficial": float(e.vencedor_pct),
                "lider_1t": e.lider_1t,
                "lider_1t_pct": None if pd.isna(e.lider_1t_pct) else float(e.lider_1t_pct),
                "vice_1t_pct": None if pd.isna(e.vice_1t_pct) else float(e.vice_1t_pct),
                "n": n,
                "acertaram": int(d["acertou"].sum()),
                "erraram": int((~d["acertou"]).sum()),
                "subestimaram": int((d["erro"] < 0).sum()),
                "erro_medio": float(d["erro"].mean()) if n else None,
                "erro_abs_medio": float(d["erro"].abs().mean()) if n else None,
                "poucos": n < MIN_INSTITUTOS,
            }
        )
    return pd.DataFrame(linhas)


def _sinal(v: float) -> str:
    return f"{v:+.1f}".replace("-", "−")


def cartoes_historico(resumo: pd.DataFrame) -> list[dict[str, str]]:
    """Textos dos cartões de destaque, todos calculados dos dados (nada fixo no texto)."""
    r = resumo.set_index("ano")
    atual = r.loc[resumo["ano"].max()]
    ano = int(atual.name)
    anteriores = r.drop(index=ano)
    cartoes: list[dict[str, str]] = []

    # 1º turno x 2º turno
    viradas = r[r["lider_1t"] != r["vencedor"]]
    if list(viradas.index) == [ano]:
        cartoes.append(
            {
                "titulo": "Virada inédita",
                "texto": f"Em {ano}, pela primeira vez desde {int(r.index.min())}, quem liderou o 1º turno perdeu o "
                "2º: "
                f"{atual['lider_1t']} teve {atual['lider_1t_pct']:.2f}% e {atual['vencedor']} "
                f"{atual['vice_1t_pct']:.2f}%, mas {atual['vencedor']} venceu com {atual['oficial']:.2f}% dos "
                f"válidos. Nas {len(anteriores)} eleições anteriores, o líder do 1º turno sempre venceu.",
            }
        )

    # todos os institutos abaixo do vencedor
    com_pesquisa = r[r["n"] > 0]
    todos_sub = [int(a) for a, x in com_pesquisa.iterrows() if x["subestimaram"] == x["n"]]
    if todos_sub == [ano]:
        cartoes.append(
            {
                "titulo": "Todos subestimaram o vencedor",
                "texto": f"Em {ano}, os {int(atual['n'])} institutos deram a {atual['vencedor']} menos votos "
                f"válidos do que ele teve nas urnas. Nas outras {len(com_pesquisa) - 1} eleições levantadas, ao "
                "menos um instituto ficou acima do resultado do vencedor.",
            }
        )

    # quantos apontavam o perdedor
    prop = com_pesquisa.assign(p=com_pesquisa["erraram"] / com_pesquisa["n"])["p"]
    if prop.idxmax() == ano:
        outro = prop.drop(index=ano)
        cartoes.append(
            {
                "titulo": "Quem apontava o perdedor",
                "texto": f"Em {ano}, {int(atual['erraram'])} de {int(atual['n'])} institutos ({prop[ano]:.0%}) tinham "
                f"{atual['perdedor']} à frente na última pesquisa. É a maior parcela entre as eleições levantadas "
                f"(a segunda maior foi {int(outro.idxmax())}, com {outro.max():.0%}).",
            }
        )

    # erro médio absoluto
    ordem = com_pesquisa["erro_abs_medio"].sort_values(ascending=False)
    posicao = list(ordem.index).index(ano) + 1
    base = f"O erro médio de {ano} foi {_sinal(atual['erro_medio'])} p.p. (em módulo, {atual['erro_abs_medio']:.1f})"
    cartoes.append(
        {
            "titulo": "Tamanho do erro",
            "texto": f"{base}: {'o maior' if posicao == 1 else f'o {posicao}º maior'} entre as {len(ordem)} eleições "
            f"com pesquisas levantadas"
            + (f" (antes, {int(ordem.index[1])}: {ordem.iloc[1]:.1f})." if posicao == 1 else "."),
        }
    )
    return cartoes


def grafico_historico(resumo: pd.DataFrame) -> go.Figure:
    """Barras por eleição: parcela de institutos que apontavam o vencedor (cinza) e o perdedor (laranja).

    O eixo y usa posições numéricas (0, 1, 2...) com o ano como rótulo: com os anos como texto, o Plotly os
    lê como números nas anotações e estica o eixo até 2026 (barras e rótulos somem num canto).
    """
    anos = [str(a) for a in resumo["ano"]]
    pos = list(range(len(anos)))

    def pct(col: str) -> list[float]:
        return [(100 * x / n) if n else 0 for x, n in zip(resumo[col], resumo["n"], strict=True)]

    fig = go.Figure()
    estilos = (
        ("acertaram", "Apontavam o vencedor", COR_PLACAR_EMPATE, "#f5f0e8"),
        ("erraram", "Apontavam o perdedor", COR_ERRARAM, "#17130e"),
    )
    for col, nome, cor, cor_texto in estilos:
        fig.add_trace(
            go.Bar(
                y=pos,
                x=pct(col),
                name=nome,
                orientation="h",
                width=0.42,
                marker={"color": cor},
                text=[str(v) if n and v else "" for v, n in zip(resumo[col], resumo["n"], strict=True)],
                textposition="inside",
                insidetextanchor="middle",
                textangle=0,  # números em pé (horizontais), nunca deitados
                textfont={"size": 15, "color": cor_texto, "family": FONTE_ROTULO},
                constraintext="none",
                customdata=list(zip(anos, resumo[col], resumo["n"], strict=True)),
                hovertemplate="%{customdata[0]}: %{customdata[1]} de %{customdata[2]} institutos<extra>"
                + nome
                + "</extra>",
            )
        )
    notas = []
    for i, r in enumerate(resumo.itertuples()):
        if not r.n:
            texto = "sem pesquisa final confirmada"
        else:
            texto = f"erro médio {_sinal(r.erro_medio)} p.p. · {r.n} {'instituto' if r.n == 1 else 'institutos'}" + (
                " (poucos)" if r.poucos else ""
            )
        notas.append(  # o texto fica logo acima da barra da eleição, alinhado à esquerda (cabe no celular)
            {
                "text": texto,
                "x": 0,
                "xref": "paper",
                "xanchor": "left",
                "y": i - 0.24,
                "yref": "y",
                "yanchor": "bottom",
                "showarrow": False,
                "font": {"size": 13},
            }
        )
    fig.update_layout(
        **_layout(
            70 + 52 * len(resumo),
            barmode="stack",
            showlegend=True,
            # legenda estática: clicar nela não esconde nem mostra as barras
            legend={
                "orientation": "h",
                "y": 1.0,
                "yanchor": "bottom",
                "x": 0,
                "font": {"family": FONTE_ROTULO, "size": 12},
                "itemclick": False,
                "itemdoubleclick": False,
            },
            margin={"l": 50, "r": 20, "t": 40, "b": 30},
            annotations=notas,
        )
    )
    fig.update_yaxes(
        tickmode="array",
        tickvals=pos,
        ticktext=anos,
        range=[len(anos) - 0.5, -0.5],  # fixo: a primeira eleição fica no topo
        autorange=False,
        showgrid=False,
        zeroline=False,
        ticks="",
        tickfont={"size": 14},
    )
    fig.update_xaxes(
        range=[0, 100], showgrid=True, gridcolor=COR_GRADE, zeroline=False, ticksuffix="%", tickfont={"size": 13}
    )
    return travar_zoom(fig)


def dados_historico(pasta: Path, erros_2026: pd.DataFrame) -> dict[str, Any]:
    """Tudo o que a tela histórica precisa: resumo, cartões e figura."""
    eleicoes, pesquisas = carregar_historico(pasta)
    resumo = resumo_historico(eleicoes, erros_historicos(eleicoes, pesquisas, erros_2026))
    return {"resumo": resumo, "cartoes": cartoes_historico(resumo), "figura": grafico_historico(resumo)}
