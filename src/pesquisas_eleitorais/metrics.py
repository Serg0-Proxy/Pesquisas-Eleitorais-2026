"""Cálculos estatísticos e de apresentação (nenhum gráfico é desenhado aqui)."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

import pandas as pd

from .config import DATA_1_TURNO, PERIODOS_GERAIS, PERIODOS_GERAIS_ABREV, PERIODOS_GERAIS_NOME

Tipo = Literal["intencao", "rejeicao"]
Vantagem = Literal["lula", "flavio", "empate"]

# (coluna de Lula, coluna de Flávio) para cada tipo de indicador
COLUNAS_TIPO: dict[Tipo, tuple[str, str]] = {
    "intencao": ("lula", "flavio"),
    "rejeicao": ("rej_lula", "rej_flavio"),
}


# ---------------------------------------------------------------------------
# Médias mensais
# ---------------------------------------------------------------------------
def media_meio_para_cima(valores: Iterable[float], casas: int = 1) -> float:
    """Média ignorando NaN, com arredondamento "meio para cima" (46,95 -> 47,0).

    Usa `Decimal` porque o `round` do Python arredonda metades para o par
    (46,95 -> 46,9) e porque floats binários erram em casos como 2,675.
    """
    v = [Decimal(str(float(x))) for x in valores if pd.notna(x)]
    if not v:
        return math.nan
    media = sum(v, Decimal(0)) / len(v)
    return float(media.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------------------
# LEMBRETE IMPORTANTE: regra da média
#
# Se um instituto publicar mais de uma pesquisa no mesmo período (mês, Out1/Out2 ou semana de
# outubro nos gráficos gerais), só a mais recente dele entra na média. As outras continuam
# valendo no placar e na tabela completa, que contam pesquisa por pesquisa.
#
# A escolha é por métrica: na intenção e no nulo vale a mais recente do instituto; na rejeição
# vale a mais recente que tenha rejeição preenchida, mesmo que não seja a mesma da intenção.
# ---------------------------------------------------------------------------
def _ultima_pesquisa_por_instituto(g: pd.DataFrame) -> pd.DataFrame:
    """Mantém só a pesquisa mais recente de cada instituto (ver o LEMBRETE acima)."""
    return g.sort_values(["data", "ord"]).groupby("instituto").tail(1)


def _ultima_com_rejeicao_por_instituto(g: pd.DataFrame) -> pd.DataFrame:
    """Igual a `_ultima_pesquisa_por_instituto`, mas só entre as pesquisas com rejeição.

    Para a média de rejeição: de cada instituto, a pesquisa mais recente do período que tenha
    rej_lula e rej_flavio (que são sempre preenchidos juntos). Institutos sem nenhuma
    pesquisa com rejeição no período ficam de fora.
    """
    return _ultima_pesquisa_por_instituto(g[g["rej_lula"].notna() & g["rej_flavio"].notna()])


def _medias(df: pd.DataFrame, coluna: str, ordem: tuple[str, ...], nomes: dict[str, str]) -> pd.DataFrame:
    """Médias por grupo de `coluna` (mês ou período), na ordem de `ordem`.

    Aplica a regra do LEMBRETE acima dentro de cada grupo. A coluna de saída continua se
    chamando `mes`/`mes_nome` para servir aos mesmos gráficos, seja o grupo um mês ou uma semana.
    """
    linhas = []
    for mes in sorted(df[coluna].unique(), key=ordem.index):
        g_mes = df[df[coluna] == mes]
        g = _ultima_pesquisa_por_instituto(g_mes)
        g_rej = _ultima_com_rejeicao_por_instituto(g_mes)
        linhas.append(
            {
                "mes": mes,
                "mes_nome": nomes[mes],
                "mes_abrev": PERIODOS_GERAIS_ABREV.get(mes, mes),
                "n": len(g_mes),
                "n_intencao": int(g["lula"].notna().sum()),
                "n_rejeicao": len(g_rej),
                "lula": media_meio_para_cima(g["lula"]),
                "flavio": media_meio_para_cima(g["flavio"]),
                "nulo": media_meio_para_cima(g["nulo"]),
                "rej_lula": media_meio_para_cima(g_rej["rej_lula"]),
                "rej_flavio": media_meio_para_cima(g_rej["rej_flavio"]),
            }
        )
    return pd.DataFrame(linhas)


def medias_periodos(df: pd.DataFrame) -> pd.DataFrame:
    """Médias por período (mês civil; outubro em semanas, Out 1 a Out 4), com a regra do LEMBRETE.

    Dentro de cada período, um instituto entra uma vez só (a pesquisa mais recente dele; na
    rejeição, a mais recente que traga rejeição).
    """
    return _medias(df, "periodo", PERIODOS_GERAIS, PERIODOS_GERAIS_NOME)


def so_com_totais(ultimas: pd.DataFrame) -> pd.DataFrame:
    """Tira quem só divulgou votos válidos (nulo = 0): sem a contagem dos inválidos, a média dos totais distorce."""
    return ultimas[ultimas["nulo"] > 0]


def totais_periodo(df: pd.DataFrame, periodo: str) -> dict[str, Any]:
    """Médias dos votos TOTAIS (Lula, Flávio e nulo/branco/NS) de um período, mais `n` e `n_total` de institutos.

    Segue a regra do LEMBRETE (a última pesquisa de cada instituto) e o corte de `so_com_totais`.
    """
    d = df[df["lula"].notna() & df["flavio"].notna() & (df["periodo"] == periodo)]
    g = _ultima_pesquisa_por_instituto(d)
    com_nulo = so_com_totais(g)
    return {
        "n": len(com_nulo),
        "n_total": len(g),
        "lula": media_meio_para_cima(com_nulo["lula"]),
        "flavio": media_meio_para_cima(com_nulo["flavio"]),
        "nulo": media_meio_para_cima(com_nulo["nulo"]),
    }


def medias_totais(df: pd.DataFrame, referencia: pd.DataFrame) -> pd.DataFrame:
    """Médias por período dos votos TOTAIS: fica de fora quem só divulgou votos válidos (nulo = 0).

    Vale a regra do LEMBRETE: primeiro a pesquisa mais recente de cada instituto no período e só então o corte;
    quem tinha a última pesquisa só em válidos sai daquele período. O resultado tem os mesmos períodos de
    `referencia` (as médias de todos os institutos): períodos sem nenhum instituto com totais ficam vazios.
    """
    d = df[df["lula"].notna() & df["flavio"].notna()]
    ultimas = d.sort_values(["data", "ord"]).groupby(["periodo", "instituto"]).tail(1)  # a mais recente de cada um
    com_nulo = so_com_totais(ultimas)
    base = referencia[["mes", "mes_nome", "mes_abrev"]]
    if com_nulo.empty:
        medias = pd.DataFrame(columns=["mes", "n_intencao", "lula", "flavio", "nulo"])
    else:
        medias = medias_periodos(com_nulo)[["mes", "n_intencao", "lula", "flavio", "nulo"]]
    saida = base.merge(medias, on="mes", how="left")
    saida["n_intencao"] = saida["n_intencao"].fillna(0).astype(int)
    saida["n"] = saida["n_intencao"]
    return saida


# ---------------------------------------------------------------------------
# Vantagem e placar
# ---------------------------------------------------------------------------
def classificar(a: float, b: float, margem: float) -> Vantagem:
    """'lula' se a > b + margem; 'flavio' se b > a + margem; senão 'empate' (técnico)."""
    dif = round(a - b, 6)
    if abs(dif) <= margem:
        return "empate"
    return "lula" if dif > 0 else "flavio"


def classificar_pesquisas(df: pd.DataFrame, tipo: Tipo) -> pd.Series:
    """Classificação de cada pesquisa que traz o indicador; as demais ficam de fora."""
    col_l, col_f = COLUNAS_TIPO[tipo]
    validas = df[df[col_l].notna() & df[col_f].notna()]
    return pd.Series(
        [classificar(r[col_l], r[col_f], r["margem_erro"]) for _, r in validas.iterrows()],
        index=validas.index,
        dtype="object",
    )


def placar(df: pd.DataFrame, tipo: Tipo) -> dict[str, int]:
    """Contagem de pesquisas com Lula à frente, empate técnico e Flávio à frente."""
    contagem = classificar_pesquisas(df, tipo).value_counts()
    return {k: int(contagem.get(k, 0)) for k in ("lula", "empate", "flavio")} | {"total": int(contagem.sum())}


def _placar_por(
    df: pd.DataFrame, tipo: Tipo, coluna: str, ordem: tuple[str, ...], nomes: dict[str, str]
) -> pd.DataFrame:
    linhas = []
    for grupo in sorted(df[coluna].unique(), key=ordem.index):
        linhas.append({"mes": grupo, "mes_nome": nomes[grupo], **placar(df[df[coluna] == grupo], tipo)})
    return pd.DataFrame(linhas)


def placar_periodos(df: pd.DataFrame, tipo: Tipo) -> pd.DataFrame:
    """Placar de cada período (colunas: mes, mes_nome, lula, empate, flavio, total)."""
    return _placar_por(df, tipo, "periodo", PERIODOS_GERAIS, PERIODOS_GERAIS_NOME)


# ---------------------------------------------------------------------------
# Erro das pesquisas em relação ao resultado oficial
# ---------------------------------------------------------------------------
def erro_ultimas_pesquisas(df: pd.DataFrame, resultado: dict) -> pd.DataFrame:
    """Última pesquisa de cada instituto feita no 2º turno, comparada ao resultado oficial.

    Entram só as pesquisas entre o 1º turno e o dia da eleição: um instituto cuja última pesquisa é
    anterior a isso (meses antes) não tem o que comparar com o resultado e fica de fora.

    A comparação é em votos válidos (cada candidato sobre a soma dos dois). `erro` é a parcela de
    Lula na pesquisa menos a do resultado, em pontos percentuais: negativo quer dizer que a pesquisa
    deu menos votos a Lula do que as urnas deram. Ordenado do mais negativo ao mais positivo.
    """
    no_2_turno = (df["data"] > pd.Timestamp(DATA_1_TURNO)) & (df["data"] <= pd.Timestamp(resultado["data"]))
    ate = df[no_2_turno]
    ult = ate.sort_values(["data", "ord"]).groupby("instituto").tail(1)
    validos_lula = ult["lula"] / (ult["lula"] + ult["flavio"]) * 100
    erros = pd.DataFrame(
        {
            "instituto": ult["instituto"],
            "data": ult["data"],
            "lula": ult["lula"],
            "flavio": ult["flavio"],
            "validos_lula": validos_lula,
            "validos_flavio": 100 - validos_lula,
            "erro": validos_lula - resultado["lula"],
        }
    )
    return erros.sort_values("erro").reset_index(drop=True)


def resumo_erro(erros: pd.DataFrame) -> dict[str, float | int | str]:
    """Números-resumo do erro: média, quantos subestimaram Lula, o mais perto e o mais longe."""
    abs_erro = erros["erro"].abs()
    perto, longe = erros.loc[abs_erro.idxmin()], erros.loc[abs_erro.idxmax()]
    return {
        "n": len(erros),
        "media": float(erros["erro"].mean()),
        "subestimaram_lula": int((erros["erro"] < 0).sum()),
        "perto_nome": str(perto["instituto"]),
        "perto_erro": float(perto["erro"]),
        "longe_nome": str(longe["instituto"]),
        "longe_erro": float(longe["erro"]),
    }


# ---------------------------------------------------------------------------
# Eixos "ampliados" dos gráficos
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class EixoSimples:
    y_min: int
    y_max: int
    passo: int


@dataclass(frozen=True)
class EixoIntencao(EixoSimples):
    """Eixo esquerdo (Lula/Flávio) ampliado + eixo direito (Nulo/NS) sempre abaixo das linhas."""

    y2_max: int = 100
    y2_ticks: tuple[int, ...] = (10, 20)


def passo_para(amplitude: float) -> int:
    return 2 if amplitude <= 12 else 4 if amplitude <= 24 else 5


def faixa_agradavel(valores: Iterable[float], pad_baixo: float, pad_cima: float, passo: int = 2) -> tuple[int, int]:
    v = list(valores)
    return (
        math.floor((min(v) - pad_baixo) / passo) * passo,
        math.ceil((max(v) + pad_cima) / passo) * passo,
    )


def eixo_simples(valores: Iterable[float], pad: float = 1.5, amplitude_minima: int = 8) -> EixoSimples:
    lo, hi = faixa_agradavel(valores, pad, pad)
    if hi - lo < amplitude_minima:
        centro = (lo + hi) / 2
        lo = math.floor((centro - amplitude_minima / 2) / 2) * 2
        hi = lo + amplitude_minima
    return EixoSimples(lo, hi, passo_para(hi - lo))


def eixo_intencao(lula_flavio: Iterable[float], nulos: Iterable[float]) -> EixoIntencao:
    lf, nu = list(lula_flavio), list(nulos)
    lo, hi = faixa_agradavel(lf, 3, 1.5)
    if hi - lo < 8:
        hi = lo + 8
    menor = min(lf)
    while (menor - lo) / (hi - lo) < 0.32:  # garante espaço para a linha de nulo embaixo
        lo -= 2
    posicao_menor = (menor - lo) / (hi - lo)
    max_nulo = max(nu)
    limite = min(0.2, posicao_menor - 0.17)
    y2_max = next((v for v in (40, 50, 60, 80, 100, 120, 150) if max_nulo / v <= limite), 150)
    ate = math.ceil(max_nulo / 10) * 10
    return EixoIntencao(lo, hi, passo_para(hi - lo), y2_max, tuple(range(10, ate + 1, 10)))
