"""Linha de comando: `pesquisas <comando>` ou `python -m pesquisas_eleitorais <comando>`."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from . import __version__
from .build import construir_site
from .config import CSV_PADRAO, REPO_URL_PADRAO, SAIDA_PADRAO
from .data import DadosInvalidos, adicionar_pesquisa, ler_csv, preparar, salvar_csv, validar
from .ferramentas import auditar, conferir, empacotar, importar, status
from .metrics import medias_periodos


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pesquisas",
        description="Dashboard de pesquisas eleitorais 2026 (2º turno) gerado em Python.",
    )
    p.add_argument("--versao", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--csv", type=Path, default=CSV_PADRAO, help=f"arquivo de dados (padrão: {CSV_PADRAO})")
    sub = p.add_subparsers(dest="comando", required=True)

    b = sub.add_parser("build", help="gera o site em HTML")
    b.add_argument("--saida", type=Path, default=SAIDA_PADRAO, help=f"pasta de saída (padrão: {SAIDA_PADRAO})")
    b.add_argument("--offline", action="store_true", help="embute o Plotly.js no HTML (arquivo autossuficiente)")
    b.add_argument("--repo-url", default=REPO_URL_PADRAO, help="link do repositório exibido no site")
    b.add_argument(
        "--historico", type=Path, help="pasta com historico.csv e historico_eleicoes.csv (padrão: pasta de dados)"
    )

    sub.add_parser("validar", help="valida o CSV (nomes, datas, somas, duplicatas…)")
    sub.add_parser("medias", help="mostra as médias por período (outubro por semana) no terminal")
    sub.add_parser("ordenar", help="ordena o CSV por data")

    sub.add_parser("status", help="resumo dos dados: total, último período, institutos e itens de atenção")
    sub.add_parser("auditar", help="procura sinais de problema (possíveis inversões Lula/Flávio, margens, duplicatas…)")
    c = sub.add_parser("conferir", help="compara o CSV com uma lista externa (colunas instituto,data,lula,flavio)")
    c.add_argument("fonte", type=Path)
    c.add_argument("--dias", type=int, default=1, help="tolerância de dias na data (padrão: 1)")
    c.add_argument("--tolerancia", type=float, default=0.55, help="tolerância nos valores, p.p. (padrão: 0,55)")
    i = sub.add_parser("importar", help="adiciona várias pesquisas de um CSV (mesmas colunas), validando tudo")
    i.add_argument("novas", type=Path)
    i.add_argument("--simular", action="store_true", help="só mostra o que entraria, sem gravar")
    e = sub.add_parser("empacotar", help="valida, gera o HTML offline e cria o CSV, o HTML e o zip da entrega")
    e.add_argument("--saida", type=Path, default=Path("entrega"), help="pasta de destino (padrão: entrega)")
    e.add_argument("--repo-url", default=REPO_URL_PADRAO)

    a = sub.add_parser("adicionar", help="adiciona uma pesquisa ao CSV (validando tudo)")
    a.add_argument("--data", required=True, help="AAAA-MM-DD do último dia de campo")
    a.add_argument("--instituto", required=True)
    a.add_argument("--lula", type=float, required=True)
    a.add_argument("--flavio", type=float, required=True)
    a.add_argument("--nulo", type=float, required=True, help="brancos, nulos, indecisos e não sabe")
    a.add_argument("--margem-erro", type=float, required=True, help="em pontos percentuais")
    a.add_argument("--rej-lula", type=float)
    a.add_argument("--rej-flavio", type=float)
    return p


def _falha(erro: DadosInvalidos) -> int:
    print(f"✗ {len(erro.erros)} problema(s):", file=sys.stderr)
    for msg in erro.erros:
        print(f"  - {msg}", file=sys.stderr)
    return 1


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.comando == "build":
            destino = construir_site(
                args.csv, args.saida, offline=args.offline, repo_url=args.repo_url, pasta_historico=args.historico
            )
            print(f"✓ site gerado em {destino}")
        elif args.comando == "validar":
            df = ler_csv(args.csv)
            erros = validar(df)
            if erros:
                return _falha(DadosInvalidos(erros))
            print(f"✓ {len(df)} pesquisas válidas em {args.csv}")
        elif args.comando == "medias":
            df = preparar(ler_csv(args.csv))
            tabela = medias_periodos(df).drop(columns=["mes", "mes_nome"]).rename(columns={"mes_abrev": "periodo"})
            print(tabela.to_string(index=False, float_format=lambda v: f"{v:.1f}"))
        elif args.comando == "ordenar":
            df = ler_csv(args.csv)
            salvar_csv(df, args.csv)
            print(f"✓ {args.csv} ordenado por data")
        elif args.comando == "status":
            print(status(ler_csv(args.csv)))
        elif args.comando == "auditar":
            achados = auditar(ler_csv(args.csv))
            for nivel in ("atenção", "info"):
                grupo = [a for a in achados if a.nivel == nivel]
                print(f"\n== {nivel.upper()} ({len(grupo)}) ==")
                for a in grupo:
                    print(f"  [{a.tipo}] {a.texto}")
        elif args.comando == "conferir":
            r = conferir(ler_csv(args.csv), pd.read_csv(args.fonte), dias=args.dias, tolerancia=args.tolerancia)
            for titulo, itens in (
                ("Na fonte e FORA do CSV", r.faltando),
                ("Valores DIFERENTES", r.diferentes),
                ("Possíveis INVERSÕES", r.invertidas),
                ("No CSV e fora da fonte (dentro do intervalo dela)", r.so_no_csv),
            ):
                print(f"\n== {titulo} ({len(itens)}) ==")
                for x in itens:
                    print(f"  {x}")
        elif args.comando == "importar":
            novas = importar(args.csv, args.novas, simular=args.simular)
            acao = "entrariam" if args.simular else "adicionadas"
            print(f"✓ {len(novas)} pesquisas {acao}:")
            for r in novas.itertuples():
                print(f"  {r.data:%Y-%m-%d} {r.instituto}: Lula {r.lula:g} / Flávio {r.flavio:g} / nulo {r.nulo:g}")
        elif args.comando == "empacotar":
            for arq in empacotar(args.csv, Path.cwd(), args.saida, args.repo_url):
                print(f"✓ {arq}")
        elif args.comando == "adicionar":
            df = adicionar_pesquisa(
                args.csv,
                data=args.data,
                instituto=args.instituto,
                lula=args.lula,
                flavio=args.flavio,
                nulo=args.nulo,
                margem_erro=args.margem_erro,
                rej_lula=args.rej_lula,
                rej_flavio=args.rej_flavio,
            )
            print(f"✓ pesquisa adicionada — agora são {len(df)} no total")
    except DadosInvalidos as erro:
        return _falha(erro)
    except (FileNotFoundError, pd.errors.EmptyDataError, pd.errors.ParserError) as erro:
        print(f"✗ {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
