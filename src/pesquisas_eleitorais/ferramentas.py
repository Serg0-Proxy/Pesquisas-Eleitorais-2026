"""Ferramentas de manutenção dos dados: auditoria, conferência com fontes externas, importação em lote,
status e empacotamento. Nenhuma altera o CSV sem validar tudo antes."""

from __future__ import annotations

import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .build import construir_site
from .config import AUDITORIA_CONFIRMADA, DATA_1_TURNO, INSTITUTOS, REPO_URL_PADRAO
from .data import DadosInvalidos, ler_csv, normalizar_instituto, preparar, salvar_csv, validar
from .metrics import medias_periodos

# ---------------------------------------------------------------------------
# Auditoria
# ---------------------------------------------------------------------------
DIAS_LACUNA = 21  # entre pesquisas seguidas do mesmo instituto, depois de 1º/09
MARGEM_MIN, MARGEM_MAX = 0.8, 3.5


@dataclass(frozen=True)
class Achado:
    nivel: str  # "atenção" (conferir na fonte) ou "info"
    tipo: str
    texto: str


def _rotulo(r: pd.Series) -> str:
    return f"{r['data']:%d/%m} {r['instituto']}"


def auditar(df: pd.DataFrame) -> list[Achado]:
    """Procura sinais de problema nos dados. Tudo aqui é **suspeita**: confirme na fonte antes de mexer."""
    achados = _auditar(df)
    return [a for a in achados if not _confirmado(a)]


def _confirmado(a: Achado) -> bool:
    """True se o achado já foi conferido na fonte (`config.AUDITORIA_CONFIRMADA`). Texto: `DD/MM Instituto: ...`."""
    cabeca = a.texto.split(":", 1)[0]
    dia_mes, _, instituto = cabeca.partition(" ")
    return any(
        ch[0][8:10] + "/" + ch[0][5:7] == dia_mes and ch[1] == instituto and ch[2] == a.tipo
        for ch in AUDITORIA_CONFIRMADA
    )


def _auditar(df: pd.DataFrame) -> list[Achado]:
    achados: list[Achado] = []
    voto = df[df["lula"].notna() & df["flavio"].notna()].copy()
    voto["dif"] = voto["lula"] - voto["flavio"]

    # 1) possível inversão Lula/Flávio: a diferença muda de sinal e destoa dos vizinhos do mesmo instituto
    for _, g in voto.sort_values("data").groupby("instituto"):
        g = g.reset_index(drop=True)
        for i, r in g.iterrows():
            viz = [g.at[j, "dif"] for j in (i - 1, i + 1) if 0 <= j < len(g)]  # type: ignore[operator]
            if not viz:
                continue
            m = sum(viz) / len(viz)
            if r["dif"] * m < 0 and abs(r["dif"] - m) >= 3 and abs(r["dif"] + m) < abs(r["dif"] - m) * 0.5:
                achados.append(
                    Achado(
                        "atenção",
                        "possível inversão",
                        f"{_rotulo(r)}: Lula {r['lula']:g} / Flávio {r['flavio']:g} destoa dos vizinhos "
                        f"(dif. {r['dif']:+.1f} contra {m:+.1f}). Confira a ordem na fonte.",
                    )
                )

    # 2) pesquisas que só trazem votos válidos (nulo 0) ou não têm intenção
    for _, r in df[df["nulo"] == 0].iterrows():
        achados.append(Achado("info", "só votos válidos", f"{_rotulo(r)}: nulo=0 (fonte só divulgou válidos)."))
    for _, r in df[df["lula"].isna()].iterrows():
        achados.append(Achado("info", "sem intenção", f"{_rotulo(r)}: sem 2º turno Lula x Flávio (só rejeição)."))

    # 3) rejeição ausente
    sem_rej = df[df["rej_lula"].isna() & df["lula"].notna()]
    if len(sem_rej):
        por_inst = sem_rej.groupby("instituto").size().sort_values(ascending=False)
        resumo = ", ".join(f"{k} ({v})" for k, v in por_inst.head(8).items())
        achados.append(Achado("info", "rejeição ausente", f"{len(sem_rej)} pesquisas sem rejeição. Mais: {resumo}."))

    # 4) margem de erro atípica
    for _, r in df[(df["margem_erro"] < MARGEM_MIN) | (df["margem_erro"] > MARGEM_MAX)].iterrows():
        achados.append(Achado("atenção", "margem atípica", f"{_rotulo(r)}: margem de ±{r['margem_erro']:g} p.p."))

    # 5) possível duplicata: mesmo instituto com datas a até 1 dia de distância
    for _, g in df.sort_values("data").groupby("instituto"):
        d = g["data"].diff().dt.days
        for idx in g.index[(d <= 1).fillna(False)]:
            achados.append(
                Achado("atenção", "possível duplicata", f"{_rotulo(df.loc[idx])}: a 1 dia de outra do mesmo instituto.")
            )

    # 6) lacunas de cadência na reta final (só institutos que seguem publicando)
    reta = df[df["data"] >= "2026-09-01"].sort_values("data")
    for nome, g in reta.groupby("instituto"):
        if len(g) < 3:
            continue
        pulo = g["data"].diff().dt.days
        for idx in pulo.index[pulo > DIAS_LACUNA]:
            achados.append(
                Achado("info", "lacuna", f"{nome}: {int(pulo[idx])} dias sem pesquisa até {g.at[idx, 'data']:%d/%m}.")
            )

    # 7) institutos cadastrados sem nenhuma pesquisa (ou só antes do 1º turno)
    for nome in INSTITUTOS:
        sub = df[df["instituto"] == nome]
        if sub.empty:
            achados.append(Achado("info", "sem pesquisas", f"{nome}: cadastrado, mas sem nenhuma pesquisa no CSV."))
        elif (sub["data"] <= pd.Timestamp(DATA_1_TURNO)).all():
            achados.append(Achado("info", "só pré-1º turno", f"{nome}: todas as pesquisas são anteriores a 04/10."))
    return achados


# ---------------------------------------------------------------------------
# Conferência com uma lista externa (Wikipédia, agregador etc.)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Conferencia:
    faltando: list[str]
    diferentes: list[str]
    invertidas: list[str]
    so_no_csv: list[str]


def conferir(df: pd.DataFrame, fonte: pd.DataFrame, dias: int = 1, tolerancia: float = 0.55) -> Conferencia:
    """Compara com uma fonte (colunas `instituto,data,lula,flavio`). `tolerancia` aceita arredondamento."""
    faltam = {"instituto", "data", "lula", "flavio"} - set(fonte.columns)
    if faltam:
        raise DadosInvalidos(
            [f"o arquivo de fonte precisa das colunas instituto,data,lula,flavio (faltam: {', '.join(sorted(faltam))})"]
        )
    fonte = fonte.copy()
    fonte["instituto"] = fonte["instituto"].map(normalizar_instituto)
    fonte["data"] = pd.to_datetime(fonte["data"])
    ref = df[df["lula"].notna()]
    faltando, diferentes, invertidas = [], [], []
    for r in fonte.itertuples():
        perto = ref[(ref["instituto"] == r.instituto) & ((ref["data"] - r.data).abs() <= pd.Timedelta(days=dias))]
        rotulo = f"{r.data:%Y-%m-%d} {r.instituto}: fonte Lula {r.lula:g} / Flávio {r.flavio:g}"
        if perto.empty:
            faltando.append(rotulo)
            continue
        x = perto.iloc[0]
        if abs(x["lula"] - r.lula) <= tolerancia and abs(x["flavio"] - r.flavio) <= tolerancia:
            continue
        if abs(x["lula"] - r.flavio) <= tolerancia and abs(x["flavio"] - r.lula) <= tolerancia:
            invertidas.append(f"{rotulo}; CSV tem Lula {x['lula']:g} / Flávio {x['flavio']:g} (INVERTIDA)")
        else:
            diferentes.append(f"{rotulo}; CSV tem Lula {x['lula']:g} / Flávio {x['flavio']:g}")
    so_csv = []
    for x in ref.itertuples():
        achou = fonte[(fonte["instituto"] == x.instituto) & ((fonte["data"] - x.data).abs() <= pd.Timedelta(days=dias))]
        if achou.empty:
            so_csv.append(f"{x.data:%Y-%m-%d} {x.instituto}: Lula {x.lula:g} / Flávio {x.flavio:g}")
    # só interessa o que cai dentro do intervalo coberto pela fonte
    ini, fim = fonte["data"].min(), fonte["data"].max()
    so_csv = [s for s in so_csv if ini <= pd.Timestamp(s[:10]) <= fim]
    return Conferencia(faltando, diferentes, invertidas, so_csv)


# ---------------------------------------------------------------------------
# Importação em lote
# ---------------------------------------------------------------------------
def importar(csv_base: Path, novas: Path, simular: bool = False) -> pd.DataFrame:
    """Acrescenta várias pesquisas de uma vez (mesmas colunas do CSV; apelidos de instituto são aceitos).

    Valida o conjunto inteiro; se algo falhar, nada é gravado. Devolve só as linhas novas."""
    base = ler_csv(csv_base)
    nova = pd.read_csv(novas, dtype={"instituto": str})
    faltam = [c for c in base.columns if c not in nova.columns]
    if faltam:
        raise DadosInvalidos([f"{novas}: faltam as colunas {faltam}"])
    nova = nova[list(base.columns)].copy()
    nova["data"] = pd.to_datetime(nova["data"], format="%Y-%m-%d")
    nova["instituto"] = nova["instituto"].map(normalizar_instituto)
    for c in base.columns.difference(["data", "instituto"]):
        nova[c] = pd.to_numeric(nova[c], errors="coerce").astype("float64")
    junto = pd.concat([base, nova], ignore_index=True).sort_values("data", kind="stable").reset_index(drop=True)
    erros = validar(junto)
    if erros:
        raise DadosInvalidos(erros)
    if not simular:
        salvar_csv(junto, csv_base)
    return nova


# ---------------------------------------------------------------------------
# Status
# ---------------------------------------------------------------------------
def status(df: pd.DataFrame) -> str:
    """Resumo de uma tela: tamanho dos dados, último período e institutos."""
    p = preparar(df)
    m = medias_periodos(p)
    u = m.iloc[-1]
    periodo = f"{df['data'].min():%d/%m} a {df['data'].max():%d/%m/%Y}"
    linhas = [
        f"{len(df)} pesquisas · {df['instituto'].nunique()} institutos · {periodo}",
        f"{u['mes_nome']}: Lula {u['lula']:.1f}% · Flávio {u['flavio']:.1f}% · nulo {u['nulo']:.1f}% "
        f"({int(u['n_intencao'])} institutos)",
    ]
    if not np.isnan(u["rej_lula"]):
        linhas.append(
            f"Rejeição: Lula {u['rej_lula']:.1f}% · Flávio {u['rej_flavio']:.1f}% ({int(u['n_rejeicao'])} institutos)"
        )
    avisos = [a for a in auditar(df) if a.nivel == "atenção"]
    linhas.append(f"Itens de atenção na auditoria: {len(avisos)} (rode `pesquisas auditar`)")
    linhas.append("")
    por = df.groupby("instituto").agg(n=("data", "size"), ultima=("data", "max")).sort_values("ultima", ascending=False)
    linhas += [f"  {i:38} {r.n:3d} pesquisas · última {r.ultima:%d/%m}" for i, r in por.iterrows()]
    return "\n".join(linhas)


# ---------------------------------------------------------------------------
# Empacotamento para entrega
# ---------------------------------------------------------------------------
IGNORAR = {
    ".venv",
    "venv",
    "site",
    "entrega",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".git",
    ".coverage",
}


def _arquivos_do_pacote(raiz: Path, excluir: Path | None = None) -> list[Path]:
    """Arquivos do projeto para o zip, sem lixo e sem a pasta de saída (`excluir`), para o zip não se incluir."""
    excluir = excluir.resolve() if excluir else None
    return sorted(
        p
        for p in raiz.rglob("*")
        if p.is_file()
        and (excluir is None or excluir not in p.resolve().parents)
        and not (set(p.relative_to(raiz).parts) & IGNORAR)
        and not any(parte.endswith(".egg-info") for parte in p.relative_to(raiz).parts)
        and p.suffix != ".pyc"
    )


def empacotar(csv: Path, raiz: Path, saida: Path, repo_url: str = REPO_URL_PADRAO) -> list[Path]:
    """Valida, gera o HTML offline e cria os 3 arquivos de entrega em `saida`:
    pesquisas.csv, dashboard-python.html e o zip do projeto."""
    erros = validar(ler_csv(csv))
    if erros:
        raise DadosInvalidos(erros)
    saida.mkdir(parents=True, exist_ok=True)
    html = construir_site(csv, saida / "_site", offline=True, repo_url=repo_url)
    destino_html = saida / "dashboard-python.html"
    destino_html.write_bytes(html.read_bytes())
    destino_csv = saida / "pesquisas.csv"
    destino_csv.write_bytes(csv.read_bytes())
    pacote = saida / "pesquisas-eleitorais-2026-python.zip"
    arquivos = _arquivos_do_pacote(raiz, excluir=saida)
    temporario = pacote.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporario, "w", zipfile.ZIP_DEFLATED) as z:
        for arq in arquivos:
            z.write(arq, Path(raiz.name) / arq.relative_to(raiz))
    temporario.replace(pacote)
    shutil.rmtree(saida / "_site", ignore_errors=True)
    return [destino_csv, destino_html, pacote]
