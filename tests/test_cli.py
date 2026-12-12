from __future__ import annotations

from pathlib import Path

import pytest

from pesquisas_eleitorais.cli import main
from pesquisas_eleitorais.config import CSV_PADRAO


def test_validar_e_status_pelo_cli(csv_exemplo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--csv", str(csv_exemplo), "validar"]) == 0
    assert "4 pesquisas válidas" in capsys.readouterr().out
    assert main(["--csv", str(csv_exemplo), "status"]) == 0
    assert "4 pesquisas" in capsys.readouterr().out


def test_adicionar_grava_na_ordem_e_recusa_instituto_desconhecido(
    csv_exemplo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = [
        "--csv",
        str(csv_exemplo),
        "adicionar",
        "--lula",
        "45",
        "--flavio",
        "45",
        "--nulo",
        "10",
        "--margem-erro",
        "2",
    ]
    assert main([*base, "--data", "2026-03-01", "--instituto", "XPTO"]) == 1
    assert "instituto desconhecido" in capsys.readouterr().err
    assert main([*base, "--data", "2026-01-15", "--instituto", "Datafolha"]) == 0
    linhas = csv_exemplo.read_text(encoding="utf-8").splitlines()
    assert linhas[2].startswith("2026-01-15,Datafolha")


def test_csv_inexistente_da_erro_claro(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--csv", str(tmp_path / "nao.csv"), "validar"]) == 1
    assert "No such file" in capsys.readouterr().err


def test_conferir_com_fonte_sem_colunas_nao_gera_traceback(
    csv_exemplo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fonte = tmp_path / "f.csv"
    fonte.write_text("a,b\n1,2\n", encoding="utf-8")
    assert main(["--csv", str(csv_exemplo), "conferir", str(fonte)]) == 1
    assert "faltam" in capsys.readouterr().err


def test_build_com_csv_fora_da_pasta_de_dados_usa_o_historico_do_projeto(tmp_path: Path) -> None:
    copia = tmp_path / "copia.csv"
    copia.write_bytes(CSV_PADRAO.read_bytes())
    saida = tmp_path / "site"
    assert main(["--csv", str(copia), "build", "--saida", str(saida)]) == 0
    html = (saida / "index.html").read_text(encoding="utf-8")
    assert "<title>" in html and (saida / "data" / "pesquisas.csv").exists()
