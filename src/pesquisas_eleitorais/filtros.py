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
    grafico_intencao_mensal,
    grafico_placar_pontos,
    grafico_rejeicao_mensal,
    lista_institutos,
)
from .config import limites_periodo
from .metrics import medias_periodos, medias_totais, placar_periodos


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


def _aviso_totais(med: pd.DataFrame, med_t: pd.DataFrame, unico: bool) -> str | None:
    """Texto do triângulo laranja do gráfico em votos totais: períodos com menos institutos (ou pesquisas).

    Ficam de fora dos votos totais as pesquisas que só divulgaram votos válidos.
    """
    if not med_t["lula"].notna().any():
        return "Este instituto só divulgou votos válidos: o gráfico mostra só votos válidos."
    coluna = "n" if unico else "n_intencao"
    coisa = "pesquisas" if unico else "institutos"
    menos = [
        f"{m.mes_nome} ({t} de {n})" if t else f"{m.mes_nome} (nenhum)"
        for m, n, t in zip(med.itertuples(), med[coluna], med_t["n_intencao"], strict=True)
        if n and t < n
    ]
    if not menos:
        return None
    return (
        f"Nos votos totais, ficam de fora as pesquisas que só divulgaram votos válidos. Períodos com menos {coisa}: "
        + ", ".join(menos)
        + "."
    )


def _variante(
    df: pd.DataFrame, med_geral: pd.DataFrame, med_geral_t: pd.DataFrame, instituto: str | None
) -> dict[str, Any]:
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
        hero[p] = cartao_principal(med, p, ordem, unico, d)
        textos[p] = destaques(d, med, med_geral, p, ordem, instituto)
    med_t = medias_totais(d, med)
    fig_validos = grafico_intencao_mensal(med, unico=unico, comparar=comparar)
    fig_totais = grafico_intencao_mensal(med_t, unico=unico, comparar=med_geral_t if unico else None, modo="totais")
    return {
        "periodos": list(med["mes"]),
        # o gráfico segue o seletor do cartão principal: votos válidos (padrão) ou votos totais
        "fig_intencao": _json_figura(fig_validos),
        "fig_intencao_totais": _json_figura(fig_totais if fig_totais is not None else fig_validos),
        "aviso_grafico": _aviso_totais(med, med_t, unico),
        "fig_rejeicao": _json_figura(grafico_rejeicao_mensal(med, unico=unico, comparar=comparar))
        if tem_rejeicao
        else None,
        # o Placar não filtra por instituto: só a variante "todos" leva os dados dele
        "fig_placar_intencao": _json_figura(grafico_placar_pontos(d, "intencao")) if not unico else None,
        "fig_placar_rejeicao": _json_figura(grafico_placar_pontos(d, "rejeicao")) if not unico else None,
        "placar": {"intencao": _placar_cartoes(d, "intencao"), "rejeicao": _placar_cartoes(d, "rejeicao")}
        if not unico
        else None,
        "kpis": kpis_ate,
        "hero": hero,
        "destaques": textos,
        "tabela_intencao": _tabela_intencao(med),
        "tabela_rejeicao": _tabela_rejeicao(med),
    }


def construir_filtros(df: pd.DataFrame, med_geral: pd.DataFrame) -> dict[str, Any]:
    """Dados dos filtros: a chave "" é "todos os institutos"; as demais são um instituto cada."""
    institutos = lista_institutos(df)
    med_geral_t = medias_totais(df, med_geral)
    variantes = {"": _variante(df, med_geral, med_geral_t, None)}
    variantes.update({nome: _variante(df, med_geral, med_geral_t, nome) for nome in institutos})
    return {
        "ordem": list(med_geral["mes"]),
        "nomes": dict(zip(med_geral["mes"], med_geral["mes_nome"], strict=True)),
        "institutos": institutos,
        "limites": {
            c: [a.isoformat(), b.isoformat()] for c, (a, b) in ((c, limites_periodo(c)) for c in med_geral["mes"])
        },
        "variantes": variantes,
    }


def _arredondar(obj: Any, casas: int = 4) -> Any:
    """Corta o ruído de ponto flutuante (0.30000000000000004) para o JSON embutido ficar menor."""
    if isinstance(obj, float):
        return round(obj, casas)
    if isinstance(obj, dict):
        return {k: _arredondar(v, casas) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [_arredondar(v, casas) for v in obj]
    return obj


def para_json_seguro(dados: dict[str, Any]) -> str:
    """JSON para embutir dentro de <script type="application/json"> (sem '<' que feche a tag).

    Floats saem com até 4 casas decimais (invisível nos gráficos, que mostram no máximo 1-2)."""
    return json.dumps(_arredondar(dados), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
