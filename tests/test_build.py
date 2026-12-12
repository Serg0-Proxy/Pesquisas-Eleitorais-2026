from __future__ import annotations

import base64
import io

import pandas as pd

from pesquisas_eleitorais.build import _data_uri_csv
from pesquisas_eleitorais.config import RESULTADO_FINAL, comparecimento
from pesquisas_eleitorais.filtros import para_json_seguro


def test_csv_embutido_tem_bom_e_o_pandas_le_normalmente() -> None:
    uri = _data_uri_csv("data,instituto\n2026-01-01,Veritá\n")
    bruto = base64.b64decode(uri.split("base64,", 1)[1])
    assert bruto.startswith(b"\xef\xbb\xbf")
    df = pd.read_csv(io.BytesIO(bruto))
    assert list(df.columns) == ["data", "instituto"] and df.loc[0, "instituto"] == "Veritá"


def test_json_embutido_arredonda_floats_e_escapa_o_sinal_de_menor() -> None:
    texto = para_json_seguro({"y": [0.30000000000000004, 1.23456789], "t": "</script>"})
    assert '"y":[0.3,1.2346]' in texto
    assert "<" not in texto


def test_comparecimento_soma_todos_os_votos_do_resultado() -> None:
    assert comparecimento() == sum(RESULTADO_FINAL["votos"].values()) == 128_236_074
