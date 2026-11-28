"""Interface de linha de comando."""

from __future__ import annotations

import argparse
import csv
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .analise import resumir
from .categorizador import Categorizador
from .leitor import ErroDeLeitura, ler_extrato
from .relatorio import salvar_html, texto_terminal


def _limite(texto: str) -> tuple[str, Decimal]:
    """Converte 'Alimentação=500' em ('Alimentação', Decimal('500'))."""
    if "=" not in texto:
        raise argparse.ArgumentTypeError("use o formato Categoria=valor, ex.: Lazer=200")
    categoria, valor = texto.split("=", 1)
    try:
        return categoria.strip(), Decimal(valor.replace(",", "."))
    except InvalidOperation as erro:
        raise argparse.ArgumentTypeError(f"valor inválido: {valor}") from erro


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gastos",
        description="Analisa um extrato bancário em CSV e gera um relatório de gastos.",
    )
    parser.add_argument("arquivo", type=Path, help="CSV com as colunas data, descricao e valor")
    parser.add_argument("-r", "--regras", type=Path, help="JSON com regras de categorias personalizadas")
    parser.add_argument("-o", "--html", type=Path, help="caminho para salvar o relatório HTML")
    parser.add_argument("-m", "--mes", help="filtra um mês específico (AAAA-MM)")
    parser.add_argument("-l", "--limite", type=_limite, action="append", default=[],
                        metavar="CATEGORIA=VALOR", help="limite mensal por categoria (pode repetir)")
    parser.add_argument("--exportar-csv", type=Path, help="salva as transações já categorizadas em CSV")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = criar_parser().parse_args(argv)

    try:
        transacoes = ler_extrato(args.arquivo)
        categorizador = Categorizador.de_arquivo(args.regras) if args.regras else Categorizador()
    except (FileNotFoundError, ErroDeLeitura, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    transacoes = categorizador.aplicar(transacoes)
    if args.mes:
        transacoes = [t for t in transacoes if t.mes == args.mes]
        if not transacoes:
            print(f"Nenhuma transação encontrada em {args.mes}.", file=sys.stderr)
            return 1

    resumo = resumir(transacoes, limites=dict(args.limite))
    print(texto_terminal(resumo))

    if args.html:
        caminho = salvar_html(resumo, args.html)
        print(f"\nRelatório HTML salvo em: {caminho}")

    if args.exportar_csv:
        args.exportar_csv.parent.mkdir(parents=True, exist_ok=True)
        with args.exportar_csv.open("w", newline="", encoding="utf-8") as arquivo:
            escritor = csv.writer(arquivo, delimiter=";")
            escritor.writerow(["data", "descricao", "valor", "categoria"])
            for t in transacoes:
                escritor.writerow([t.data.strftime("%d/%m/%Y"), t.descricao, f"{t.valor:.2f}", t.categoria])
        print(f"CSV categorizado salvo em: {args.exportar_csv}")

    return 0
