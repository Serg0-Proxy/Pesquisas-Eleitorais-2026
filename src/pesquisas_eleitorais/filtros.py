"""Resultados pré-calculados para os filtros do dashboard (De, Até e Instituto).

Os filtros só mudam o que é EXIBIDO: o Python calcula antes as médias, os cartões, o placar e os
gráficos de "todos os institutos" e de cada instituto, e o JavaScript apenas troca de um para
outro e recorta o intervalo De–Até. Nenhuma conta é feita no navegador.
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from .analises import cartao_principal, destaques, validos_lula
from .cartoes import kpis
from .charts import (
    PLACAR_ALTURA_BASE,
    PLACAR_ALTURA_LINHA,
    grafico_intencao_mensal,
    grafico_placar,
    grafico_rejeicao_mensal,
    lista_institutos,
)
from .metrics import medias_periodos, placar_periodos


def _json_figura(fig: Any) -> dict[str, Any] | None:
    return None if fig is None else json.loads(fig.to_json())


def _placar_cartoes(d: pd.DataFrame, tipo: str) -> list[dict[str, Any]]:
    """Cartões do placar "por período": só períodos com pelo menos uma pesquisa para contar."""
    tabela = placar_periodos(d, tipo)  # type: ignore[arg-type]
    return [
        {c: (r[c] if c == "mes_nome" else int(r[c])) for c in ("mes_nome", "lula", "empate", "flavio", "total")}
        | {"mes": r["mes"]}
        for r in tabela.to_dict("records")
        if r["total"] > 0
    ]


def _tabela_intencao(med: pd.DataFrame) -> list[dict[str, Any]]:
    """Linhas da tabela "ver dados" da intenção de voto: o que o gráfico mostra, período a período."""
    linhas = []
    for r in med[med["lula"].notna()].itertuples():
        v = validos_lula(r.lula, r.flavio)
        linhas.append(
            {
                "mes": r.mes,
                "periodo": r.mes_nome,
                "lula": r.lula,
                "flavio": r.flavio,
                "nulo": None if pd.isna(r.nulo) else r.nulo,
                "validos_lula": round(v, 1),
                "validos_flavio": round(100 - v, 1),
                "n": int(r.n_intencao),
            }
        )
    return linhas


def _tabela_rejeicao(med: pd.DataFrame) -> list[dict[str, Any]]:
    return [
        {
            "mes": r.mes,
            "periodo": r.mes_nome,
            "rej_lula": r.rej_lula,
            "rej_flavio": r.rej_flavio,
            "n": int(r.n_rejeicao),
        }
        for r in med[med["rej_lula"].notna()].itertuples()
    ]


def _variante(df: pd.DataFrame, med_geral: pd.DataFrame, instituto: str | None) -> dict[str, Any]:
    """Tudo o que a tela mostra para um filtro de instituto (None = todos os institutos)."""
    d = df if instituto is None else df[df["instituto"] == instituto]
    unico = instituto is not None
    med = medias_periodos(d)
    comparar = med_geral if unico else None  # um instituto é desenhado contra a média geral
    ordem = list(med_geral["mes"])
    tem_rejeicao = bool(med["rej_lula"].notna().any())

    kpis_ate, hero, textos = {}, {}, {}
    for p in ordem:  # cartões "até" cada período: o último período com dado dentro do recorte
        recorte = med[[ordem.index(c) <= ordem.index(p) for c in med["mes"]]].reset_index(drop=True)
        kpis_ate[p] = {
            "intencao": kpis(recorte, "intencao", unico=unico),
            "rejeicao": kpis(recorte, "rejeicao", unico=unico),
        }
        hero[p] = cartao_principal(med, p, ordem, unico)
        textos[p] = destaques(d, med, med_geral, p, ordem, instituto)
    return {
        "periodos": list(med["mes"]),
        "fig_intencao": _json_figura(grafico_intencao_mensal(med, unico=unico, comparar=comparar)),
        "fig_rejeicao": _json_figura(grafico_rejeicao_mensal(med, unico=unico, comparar=comparar))
        if tem_rejeicao
        else None,
        "fig_placar_intencao": _json_figura(grafico_placar(d, "intencao")),
        "fig_placar_rejeicao": _json_figura(grafico_placar(d, "rejeicao")),
        "placar": {"intencao": _placar_cartoes(d, "intencao"), "rejeicao": _placar_cartoes(d, "rejeicao")},
        "kpis": kpis_ate,
        "hero": hero,
        "destaques": textos,
        "tabela_intencao": _tabela_intencao(med),
        "tabela_rejeicao": _tabela_rejeicao(med),
    }


def construir_filtros(df: pd.DataFrame, med_geral: pd.DataFrame) -> dict[str, Any]:
    """Dados dos filtros: a chave "" é "todos os institutos"; as demais são um instituto cada."""
    institutos = lista_institutos(df)
    variantes = {"": _variante(df, med_geral, None)}
    variantes.update({nome: _variante(df, med_geral, nome) for nome in institutos})
    return {
        "ordem": list(med_geral["mes"]),
        "nomes": dict(zip(med_geral["mes"], med_geral["mes_nome"], strict=True)),
        "institutos": institutos,
        "altura_placar": {"base": PLACAR_ALTURA_BASE, "linha": PLACAR_ALTURA_LINHA},
        "variantes": variantes,
    }


def para_json_seguro(dados: dict[str, Any]) -> str:
    """JSON para embutir dentro de <script type="application/json"> (sem '<' que feche a tag)."""
    return json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
