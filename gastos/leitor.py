"""Leitura e normalização de extratos bancários em CSV."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

FORMATOS_DATA = ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y")


@dataclass(frozen=True)
class Transacao:
    data: date
    descricao: str
    valor: Decimal  # negativo = saída, positivo = entrada
    categoria: str = "Outros"

    @property
    def mes(self) -> str:
        return self.data.strftime("%Y-%m")

    @property
    def eh_gasto(self) -> bool:
        return self.valor < 0


class ErroDeLeitura(ValueError):
    """Linha ou arquivo em formato inválido."""


def converter_data(texto: str) -> date:
    texto = texto.strip()
    for formato in FORMATOS_DATA:
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    raise ErroDeLeitura(f"Data inválida: {texto!r}")


def converter_valor(texto: str) -> Decimal:
    """Aceita '1.234,56', '-45,90', 'R$ 10,00' e '1234.56'."""
    limpo = texto.strip().replace("R$", "").replace(" ", "")
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        return Decimal(limpo)
    except InvalidOperation as erro:
        raise ErroDeLeitura(f"Valor inválido: {texto!r}") from erro


def _detectar_separador(amostra: str) -> str:
    try:
        return csv.Sniffer().sniff(amostra, delimiters=";,").delimiter
    except csv.Error:
        return ";"


def ler_extrato(caminho: str | Path) -> list[Transacao]:
    """Lê um CSV com as colunas data, descricao e valor (cabeçalho obrigatório)."""
    caminho = Path(caminho)
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    conteudo = caminho.read_text(encoding="utf-8-sig")
    separador = _detectar_separador(conteudo[:2048])
    leitor = csv.DictReader(conteudo.splitlines(), delimiter=separador)

    colunas = {c.strip().lower() for c in (leitor.fieldnames or [])}
    faltando = {"data", "descricao", "valor"} - colunas
    if faltando:
        raise ErroDeLeitura(f"Colunas ausentes no CSV: {', '.join(sorted(faltando))}")

    transacoes = []
    for numero, linha in enumerate(leitor, start=2):
        linha = {k.strip().lower(): (v or "") for k, v in linha.items() if k}
        if not any(linha.values()):
            continue
        try:
            transacoes.append(
                Transacao(
                    data=converter_data(linha["data"]),
                    descricao=linha["descricao"].strip(),
                    valor=converter_valor(linha["valor"]),
                )
            )
        except ErroDeLeitura as erro:
            raise ErroDeLeitura(f"Linha {numero}: {erro}") from erro
    return transacoes
