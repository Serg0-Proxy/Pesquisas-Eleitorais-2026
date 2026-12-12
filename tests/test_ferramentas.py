from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from pesquisas_eleitorais.data import DadosInvalidos, ler_csv
from pesquisas_eleitorais.ferramentas import _arquivos_do_pacote, auditar, conferir, importar, status


def _df(linhas: list[tuple[str, str, float, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "data": pd.Timestamp(d),
                "instituto": i,
                "lula": a,
                "flavio": b,
                "nulo": round(100 - a - b, 2),
                "rej_lula": float("nan"),
                "rej_flavio": float("nan"),
                "margem_erro": 2.0,
            }
            for d, i, a, b in linhas
        ]
    )


def test_auditar_aponta_possivel_inversao_de_lula_e_flavio() -> None:
    df = _df(
        [
            ("2026-08-01", "Datafolha", 43, 47),
            ("2026-08-15", "Datafolha", 49, 41),  # inversão: o vizinho está sempre com Flávio à frente
            ("2026-09-01", "Datafolha", 44, 46),
        ]
    )
    tipos = {(a.tipo, a.texto[:5]) for a in auditar(df)}
    assert ("possível inversão", "15/08") in tipos


def test_auditar_nao_acusa_serie_regular() -> None:
    df = _df(
        [("2026-08-01", "Datafolha", 44, 46), ("2026-08-15", "Datafolha", 45, 45), ("2026-09-01", "Datafolha", 44, 46)]
    )
    assert not [a for a in auditar(df) if a.tipo == "possível inversão"]


def test_conferir_acha_faltando_diferente_e_invertida() -> None:
    csv = _df(
        [
            ("2026-03-05", "Datafolha", 46, 43),
            ("2026-03-09", "Genial/Quaest", 43, 41),
            ("2026-03-20", "Atlas/Intel", 47, 46),
        ]
    )
    fonte = pd.DataFrame(
        {
            "instituto": ["Datafolha", "Quaest", "Atlas/Intel", "Futura"],
            "data": ["2026-03-05", "2026-03-09", "2026-03-20", "2026-03-10"],
            "lula": [46, 41, 40, 42.0],
            "flavio": [43, 43, 47, 48.0],
        }
    )
    r = conferir(csv, fonte)
    assert len(r.faltando) == 1 and "Futura/Apex" in r.faltando[0]  # "Futura" é apelido de Futura/Apex
    assert len(r.invertidas) == 0 or "Quaest" in r.invertidas[0]
    assert any("Atlas/Intel" in x for x in r.diferentes)
    assert not r.so_no_csv


def test_importar_simula_sem_gravar_e_depois_grava(csv_exemplo: Path, tmp_path: Path) -> None:
    novas = tmp_path / "novas.csv"
    novas.write_text(
        "data,instituto,lula,flavio,nulo,rej_lula,rej_flavio,margem_erro\n"
        "2026-03-01,quaest,44,41,15,,,2\n"
        "2026-03-02,Datafolha,45,45,10,46,44,2\n",
        encoding="utf-8",
    )
    antes = len(ler_csv(csv_exemplo))
    importar(csv_exemplo, novas, simular=True)
    assert len(ler_csv(csv_exemplo)) == antes  # simulação não grava
    novas_df = importar(csv_exemplo, novas)
    assert list(novas_df["instituto"]) == ["Genial/Quaest", "Datafolha"]  # apelido virou o nome canônico
    assert len(ler_csv(csv_exemplo)) == antes + 2


def test_importar_recusa_tudo_se_uma_linha_for_invalida(csv_exemplo: Path, tmp_path: Path) -> None:
    novas = tmp_path / "novas.csv"
    novas.write_text(
        "data,instituto,lula,flavio,nulo,rej_lula,rej_flavio,margem_erro\n"
        "2026-03-01,Datafolha,44,41,15,,,2\n"
        "2026-03-02,Datafolha,45,45,20,,,2\n",  # soma 110
        encoding="utf-8",
    )
    antes = csv_exemplo.read_text(encoding="utf-8")
    with pytest.raises(DadosInvalidos):
        importar(csv_exemplo, novas)
    assert csv_exemplo.read_text(encoding="utf-8") == antes  # nada foi gravado


def test_status_resume_os_dados(df_exemplo: pd.DataFrame) -> None:
    texto = status(df_exemplo[["data", "instituto", "lula", "flavio", "nulo", "rej_lula", "rej_flavio", "margem_erro"]])
    assert "4 pesquisas" in texto and "3 institutos" in texto


def test_pacote_ignora_arquivos_de_trabalho(tmp_path: Path) -> None:
    for caminho in (
        "src/a.py",
        "data/p.csv",
        ".venv/x.py",
        "site/index.html",
        "src/__pycache__/a.pyc",
        "x.egg-info/y.txt",
        ".git/h",
    ):
        arq = tmp_path / caminho
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text("x", encoding="utf-8")
    nomes = {p.relative_to(tmp_path).as_posix() for p in _arquivos_do_pacote(tmp_path)}
    assert nomes == {"src/a.py", "data/p.csv"}


def test_pacote_exclui_a_pasta_de_saida(tmp_path: Path) -> None:
    for caminho in ("src/a.py", "entrega/pesquisas.zip", "saida_x/dashboard.html"):
        arq = tmp_path / caminho
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text("x", encoding="utf-8")
    nomes = {p.relative_to(tmp_path).as_posix() for p in _arquivos_do_pacote(tmp_path, excluir=tmp_path / "saida_x")}
    assert nomes == {"src/a.py"}


def test_empacotar_com_saida_dentro_do_projeto_termina_e_nao_se_inclui(
    csv_exemplo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import zipfile

    from pesquisas_eleitorais import ferramentas

    def site_falso(csv: Path, saida: Path, **_: object) -> Path:
        saida.mkdir(parents=True, exist_ok=True)
        (saida / "index.html").write_text("<html></html>", encoding="utf-8")
        return saida / "index.html"

    monkeypatch.setattr(ferramentas, "construir_site", site_falso)
    raiz = tmp_path / "projeto"
    (raiz / "data").mkdir(parents=True)
    (raiz / "data" / "pesquisas.csv").write_bytes(csv_exemplo.read_bytes())
    (raiz / "README.md").write_text("x", encoding="utf-8")
    saida = raiz / "entrega"
    for _ in range(2):  # a 2ª rodada não pode levar a 1ª para dentro do zip
        arquivos = ferramentas.empacotar(raiz / "data" / "pesquisas.csv", raiz, saida)
    assert {a.name for a in arquivos} == {
        "pesquisas.csv",
        "dashboard-python.html",
        "pesquisas-eleitorais-2026-python.zip",
    }
    with zipfile.ZipFile(saida / "pesquisas-eleitorais-2026-python.zip") as z:
        nomes = z.namelist()
    assert sorted(nomes) == ["projeto/README.md", "projeto/data/pesquisas.csv"]
    assert not list(saida.glob("*.tmp"))


def test_conferir_recusa_fonte_sem_as_colunas_esperadas(df_exemplo: pd.DataFrame) -> None:
    with pytest.raises(DadosInvalidos) as erro:
        conferir(df_exemplo, pd.DataFrame({"a": [1], "b": [2]}))
    assert "faltam" in erro.value.erros[0]


def test_auditar_oculta_achados_ja_confirmados(monkeypatch: pytest.MonkeyPatch) -> None:
    from pesquisas_eleitorais import ferramentas

    df = _df(
        [
            ("2026-08-01", "VOX", 40, 44),
            ("2026-08-15", "VOX", 47, 40),
            ("2026-09-01", "VOX", 41, 45),
        ]
    )
    assert any(a.texto.startswith("15/08 VOX") for a in auditar(df))
    monkeypatch.setattr(ferramentas, "AUDITORIA_CONFIRMADA", {("2026-08-15", "VOX", "possível inversão"): "ok"})
    achados = auditar(df)
    assert not any(a.texto.startswith("15/08 VOX") for a in achados)
    assert any(a.texto.startswith("01/08 VOX") for a in achados)  # só o confirmado some
