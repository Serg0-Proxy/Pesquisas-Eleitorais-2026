"""Cartões (KPIs) do dashboard: textos e números já formatados, prontos para exibir."""

from __future__ import annotations

import pandas as pd


# ---------------------------------------------------------------------------
# Formatação
# ---------------------------------------------------------------------------
def pct(v: float) -> str:
    return "—" if pd.isna(v) else f"{v:.1f}%"


def variacao(atual: float, anterior: float | None) -> str:
    if anterior is None or pd.isna(anterior):
        return ""
    d = atual - anterior
    if abs(d) < 0.05:
        return "= vs. período anterior"
    return f"{'▲' if d > 0 else '▼'} {abs(d):.1f} pp vs. período anterior"


# ---------------------------------------------------------------------------
# Cartões
# ---------------------------------------------------------------------------
def ultimo_periodo_com_dado(med: pd.DataFrame, coluna: str) -> tuple[pd.Series | None, pd.Series | None]:
    """O período mais recente em que `coluna` foi preenchida, e o período imediatamente anterior a ele.

    Usado para os cartões: um período novo pode começar só com pesquisas sem rejeição, e nesse
    caso o cartão mostra a última média que existe, não "—". A comparação ("vs. período
    anterior") também usa o período anterior a esse.
    """
    disponiveis = med.index[med[coluna].notna()]
    if disponiveis.empty:
        return None, None
    pos = med.index.get_loc(disponiveis[-1])
    anterior = med.iloc[pos - 1] if pos > 0 else None
    return med.iloc[pos], anterior


def kpis_erro(r: dict) -> list[dict[str, str]]:
    """Três cartões do painel de erro das pesquisas."""
    quem = "subestimaram" if r["media"] < 0 else "superestimaram"
    return [
        {
            "dot": "bg-nulo",
            "rotulo": "Erro médio (parcela de Lula)",
            "valor": f"{r['media']:+.1f} p.p.",
            "classe": "",
            "sub": f"em média, as pesquisas {quem} Lula",
        },
        {
            "dot": "bg-lula",
            "rotulo": "Institutos que subestimaram Lula",
            "valor": f"{r['subestimaram_lula']} de {r['n']}",
            "classe": "lula-c",
            "sub": "última pesquisa de cada um",
        },
        {
            "dot": "bg-nulo",
            "rotulo": "Mais perto do resultado",
            "valor": str(r["perto_nome"]),
            "classe": "",
            "sub": f"{r['perto_erro']:+.1f} p.p. · mais longe: {r['longe_nome']} ({r['longe_erro']:+.1f})",
        },
    ]


def kpis(med: pd.DataFrame, tipo: str, *, unico: bool = False) -> list[dict[str, str]]:
    """Três cartões do último período com dado. `unico`: é um instituto só, então não é "média"."""
    termo = "" if unico else "média "
    col_l, col_f = ("lula", "flavio") if tipo == "intencao" else ("rej_lula", "rej_flavio")
    prefixo = "" if tipo == "intencao" else "Rej. "
    ult, ant = ultimo_periodo_com_dado(med, col_l)
    if ult is None:
        rotulo = "Nenhuma pesquisa" if tipo == "intencao" else "Nenhuma pesquisa com rejeição"
        vazio = {"dot": "bg-nulo", "rotulo": rotulo, "valor": "—", "classe": "", "sub": ""}
        return [vazio, vazio, vazio]
    dif = abs(ult[col_l] - ult[col_f])
    if dif < 1e-9:
        quem = "Empatados"
    elif ult[col_l] > ult[col_f]:
        quem = "Lula à frente" if tipo == "intencao" else "Lula mais rejeitado"
    else:
        quem = "Flávio à frente" if tipo == "intencao" else "Flávio mais rejeitado"
    return [
        {
            "dot": "bg-lula",
            "rotulo": f"{prefixo}Lula — {termo}{ult['mes_nome']}",
            "valor": pct(ult[col_l]),
            "classe": "lula-c",
            "sub": variacao(ult[col_l], None if ant is None else ant[col_l]),
        },
        {
            "dot": "bg-flavio",
            "rotulo": f"{prefixo}Flávio — {termo}{ult['mes_nome']}",
            "valor": pct(ult[col_f]),
            "classe": "flavio-c",
            "sub": variacao(ult[col_f], None if ant is None else ant[col_f]),
        },
        {
            "dot": "bg-nulo",
            "rotulo": f"Diferença · {ult['mes_nome']}",
            "valor": f"{dif:.1f} pp",
            "classe": "",
            "sub": quem,
        },
    ]
