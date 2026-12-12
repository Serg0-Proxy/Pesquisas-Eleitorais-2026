"""Gera o site estático (HTML + CSV) a partir de data/pesquisas.csv."""

from __future__ import annotations

import base64
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import plotly
import plotly.graph_objects as go
from jinja2 import Environment, PackageLoader, select_autoescape

from .analises import (
    INCLUSOES,
    PESOS,
    PESOS_INFO,
    figuras_por_periodo,
    grafico_calor,
    grafico_mudanca,
    mudanca,
    ranking,
    simulador,
    tabela_calor,
)
from .cartoes import kpis_erro
from .charts import (
    grafico_erro_pesquisas,
    grafico_intencao_mensal,
    grafico_placar_pontos,
    grafico_rejeicao_mensal,
    lista_institutos,
)
from .config import (
    CSV_PADRAO,
    PAGINA_URL,
    PERIODO_EXIBIDO,
    PERIODOS_GERAIS_NOME,
    REPO_URL_PADRAO,
    RESULTADO_FINAL,
    SAIDA_PADRAO,
    comparecimento,
)
from .data import carregar
from .filtros import construir_filtros, para_json_seguro
from .historico import dados_historico
from .metrics import (
    classificar,
    erro_ultimas_pesquisas,
    medias_periodos,
    resumo_erro,
)

CONFIG_ESTATICO = {"displayModeBar": False, "responsive": True, "scrollZoom": False, "doubleClick": False}
BADGES = {
    "lula": {"classe": "badge-lula", "texto": "Lula"},
    "flavio": {"classe": "badge-flavio", "texto": "Flávio"},
    "empate": {"classe": "badge-tie", "texto": "Empate técnico"},
}


# ---------------------------------------------------------------------------
# Formatação
# ---------------------------------------------------------------------------
def _num(v: float | None) -> str | None:
    """Mostra 46.0 como '46.0' e valores ausentes como None."""
    return None if v is None or pd.isna(v) else f"{v:.1f}"


def _figura_html(fig: go.Figure, div_id: str, config: dict[str, Any]) -> str:
    return fig.to_html(full_html=False, include_plotlyjs=False, div_id=div_id, config=config)


FONTES = (  # (família, peso, estilo, arquivo): Oswald nos rótulos e EB Garamond no texto, embutidas no HTML
    *(("Oswald", p, "normal", f"oswald-latin-{p}-normal.woff2") for p in (400, 500, 600, 700)),
    *(("EB Garamond", p, "normal", f"eb-garamond-latin-{p}-normal.woff2") for p in (400, 500, 600, 700)),
    ("EB Garamond", 400, "italic", "eb-garamond-latin-400-italic.woff2"),
)


def _css_fontes() -> str:
    """@font-face das fontes (subconjunto latino, woff2) em base64: o HTML segue funcionando sem internet."""
    pasta = Path(__file__).parent / "templates" / "fontes"
    regras = []
    for familia, peso, estilo, arquivo in FONTES:
        dados = base64.b64encode((pasta / arquivo).read_bytes()).decode("ascii")
        regras.append(
            f"@font-face {{ font-family: '{familia}'; font-weight: {peso}; font-style: {estilo}; font-display: swap; "
            f"src: url(data:font/woff2;base64,{dados}) format('woff2'); }}"
        )
    return "\n".join(regras)


def _tag_plotly(offline: bool) -> str:
    if offline:  # arquivo autossuficiente (~4,5 MB)
        return f"<script>{plotly.offline.get_plotlyjs()}</script>"
    versao = plotly.offline.get_plotlyjs_version()
    return f'<script src="https://cdn.plot.ly/plotly-{versao}.min.js" charset="utf-8"></script>'


# ---------------------------------------------------------------------------
# Blocos de contexto para o template
# ---------------------------------------------------------------------------
def _dados_js(df: pd.DataFrame, med_geral: pd.DataFrame, erros: pd.DataFrame) -> dict[str, Any]:
    """Tudo o que o JavaScript recebe pronto: filtros, simulador, ranking e tabela de erros."""
    dados = construir_filtros(df, med_geral)
    dados.update(
        {
            "simulador": simulador(df, list(med_geral["mes"])),
            "inclusoes": INCLUSOES,
            "pesos": PESOS,
            "analises": figuras_por_periodo(df),
            "ranking": ranking(df),
            "erro": [
                {
                    "instituto": r.instituto,
                    "data": f"{r.data:%d/%m}",
                    "validos_lula": round(r.validos_lula, 1),
                    "validos_flavio": round(r.validos_flavio, 1),
                    "erro": round(r.erro, 1),
                }
                for r in erros.itertuples()
            ],
        }
    )
    return dados


def _linha_media(m: Any, rotulo: str) -> dict[str, Any]:
    return {"rotulo": rotulo, **{c: _num(getattr(m, c)) for c in ("lula", "flavio", "nulo", "rej_lula", "rej_flavio")}}


def _tabelas(df: pd.DataFrame, med: pd.DataFrame) -> list[dict[str, Any]]:
    """Uma tabela por período. As linhas de média existem para "todos" e para cada instituto
    (a do instituto mostra os valores dele que entram na média); o filtro só escolhe qual aparece."""
    med_inst = {nome: medias_periodos(df[df["instituto"] == nome]).set_index("mes") for nome in lista_institutos(df)}
    tabelas = []
    for m in med.itertuples():
        linhas = []
        for r in df[df["periodo"] == m.mes].itertuples():
            tem_voto = pd.notna(r.lula) and pd.notna(r.flavio)
            linhas.append(
                {
                    "data": f"{r.data:%d/%m}",
                    "instituto": r.instituto,
                    "lula": _num(r.lula),
                    "lula_w": 0 if pd.isna(r.lula) else round(r.lula / 60 * 70),
                    "flavio": _num(r.flavio),
                    "flavio_w": 0 if pd.isna(r.flavio) else round(r.flavio / 60 * 70),
                    "nulo": _num(r.nulo),
                    "rej_lula": _num(r.rej_lula),
                    "rej_flavio": _num(r.rej_flavio),
                    "erro": f"{r.margem_erro:g}",
                    "csv": [
                        f"{r.data:%Y-%m-%d}",
                        r.instituto,
                        *(
                            None if pd.isna(x) else float(x)
                            for x in (r.lula, r.flavio, r.nulo, r.rej_lula, r.rej_flavio)
                        ),
                        float(r.margem_erro),
                    ],
                    "badge": BADGES[classificar(r.lula, r.flavio, r.margem_erro)] if tem_voto else None,
                }
            )
        medias = {"": _linha_media(m, f"Média {m.mes_nome}")}
        contagens = {"": int(m.n)}
        for nome, mi in med_inst.items():
            if m.mes in mi.index:
                x = next(mi.loc[[m.mes]].reset_index().itertuples())
                medias[nome] = _linha_media(x, f"{nome} (usado na média)")
                contagens[nome] = int(x.n)
        tabelas.append(
            {
                "codigo": m.mes,
                "mes_nome": m.mes_nome,
                "n": m.n,
                "linhas": linhas,
                "medias": medias,
                "contagens": contagens,
            }
        )
    return tabelas


def _data_uri_csv(texto: str) -> str:
    """CSV embutido no próprio HTML (data URI): o botão baixa o arquivo direto, mesmo com o
    HTML aberto sozinho do computador, sem depender da pasta data/ ao lado dele."""
    # BOM no início: o Excel reconhece o UTF-8 (acentos); o pandas o ignora ao ler
    return "data:text/csv;charset=utf-8;base64," + base64.b64encode(texto.encode("utf-8-sig")).decode("ascii")


# ---------------------------------------------------------------------------
# Construção
# ---------------------------------------------------------------------------
def _pasta_historico(csv: Path, pasta: str | Path | None) -> Path:
    if pasta is not None:
        return Path(pasta)
    return csv.parent if (csv.parent / "historico_eleicoes.csv").exists() else CSV_PADRAO.parent


def construir_site(
    csv: str | Path = CSV_PADRAO,
    saida: str | Path = SAIDA_PADRAO,
    *,
    offline: bool = False,
    repo_url: str = REPO_URL_PADRAO,
    pasta_historico: str | Path | None = None,
) -> Path:
    """Lê e valida o CSV, calcula tudo em Python e grava `<saida>/index.html`.

    O histórico dos 2ºs turnos é lido de `pasta_historico`; sem ela, usa a pasta do CSV se tiver os arquivos
    e, senão, a pasta de dados do projeto."""
    csv, saida = Path(csv), Path(saida)
    df = carregar(csv)  # lança DadosInvalidos se houver problema
    med_geral = medias_periodos(df)  # KPIs, gráficos e tabelas: outubro em quatro semanas (Out 1 a Out 4)

    erros = erro_ultimas_pesquisas(df, RESULTADO_FINAL)
    resumo = resumo_erro(erros)
    ultima = df.iloc[-1]

    historico = dados_historico(_pasta_historico(csv, pasta_historico), erros)
    contexto = {
        "plotly_js": _tag_plotly(offline),
        "fontes_css": _css_fontes(),
        "repo_url": repo_url,
        "pagina_url": PAGINA_URL,
        "comparecimento": f"{comparecimento():,}".replace(",", "."),
        "periodo": PERIODO_EXIBIDO,
        "n_pesquisas": len(df),
        "n_institutos": df["instituto"].nunique(),
        "ultima": {"data": f"{ultima['data']:%d/%m}", "instituto": ultima["instituto"]},
        "gerado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "fig_intencao": _figura_html(grafico_intencao_mensal(med_geral), "graf-intencao", CONFIG_ESTATICO),
        "fig_rejeicao": _figura_html(grafico_rejeicao_mensal(med_geral), "graf-rejeicao", CONFIG_ESTATICO),
        "fig_placar_intencao": _figura_html(
            grafico_placar_pontos(df, "intencao"), "graf-placar-intencao", CONFIG_ESTATICO
        ),
        "fig_placar_rejeicao": _figura_html(
            grafico_placar_pontos(df, "rejeicao"), "graf-placar-rejeicao", CONFIG_ESTATICO
        ),
        "filtros_json": para_json_seguro(_dados_js(df, med_geral, erros)),
        "fig_calor": _figura_html(grafico_calor(tabela_calor(df)), "graf-calor", CONFIG_ESTATICO),
        "fig_mudanca": _figura_html(grafico_mudanca(mudanca(df, "Set", "Dom4")), "graf-mudanca", CONFIG_ESTATICO),
        "mudanca_de": PERIODOS_GERAIS_NOME["Set"],
        "mudanca_ate": PERIODOS_GERAIS_NOME["Dom4"],
        "pesos_info": [(PESOS[k], PESOS_INFO[k]) for k in PESOS],
        "fig_erro": _figura_html(grafico_erro_pesquisas(erros, resumo["media"]), "graf-erro", CONFIG_ESTATICO),
        "erro_kpis": kpis_erro(resumo),
        "resultado": {"lula": f"{RESULTADO_FINAL['lula']:.2f}", "flavio": f"{RESULTADO_FINAL['flavio']:.2f}"},
        "tabelas": _tabelas(df, med_geral),
        "historico_cartoes": historico["cartoes"],
        "fig_historico": _figura_html(historico["figura"], "graf-historico", CONFIG_ESTATICO),
        "historico_resumo": historico["resumo"].to_dict("records"),
    }

    env = Environment(
        loader=PackageLoader("pesquisas_eleitorais", "templates"),
        autoescape=select_autoescape(enabled_extensions=("j2",), default_for_string=True),
    )
    medias_csv = (
        med_geral.drop(columns=["mes_abrev"])
        .rename(columns={"mes": "periodo", "mes_nome": "nome"})
        .to_csv(index=False, float_format="%g", lineterminator="\n")
    )
    contexto["csv_uri"] = _data_uri_csv(csv.read_text(encoding="utf-8"))
    contexto["medias_uri"] = _data_uri_csv(medias_csv)
    html = env.get_template("index.html.j2").render(**contexto)

    (saida / "data").mkdir(parents=True, exist_ok=True)
    (saida / "index.html").write_text(html, encoding="utf-8")
    shutil.copyfile(csv, saida / "data" / "pesquisas.csv")
    (saida / "data" / "medias_periodos.csv").write_text(medias_csv, encoding="utf-8")
    return saida / "index.html"
