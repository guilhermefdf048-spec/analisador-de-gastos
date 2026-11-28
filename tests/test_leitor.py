from datetime import date
from decimal import Decimal

import pytest

from gastos.leitor import ErroDeLeitura, converter_data, converter_valor, ler_extrato


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("1.234,56", Decimal("1234.56")),
        ("-45,90", Decimal("-45.90")),
        ("R$ 10,00", Decimal("10.00")),
        ("1234.56", Decimal("1234.56")),
        ("-3.200,00", Decimal("-3200.00")),
    ],
)
def test_converter_valor(texto, esperado):
    assert converter_valor(texto) == esperado


def test_converter_valor_invalido():
    with pytest.raises(ErroDeLeitura):
        converter_valor("abc")


@pytest.mark.parametrize("texto", ["05/09/2026", "2026-09-05", "05-09-2026"])
def test_converter_data_formatos(texto):
    assert converter_data(texto) == date(2026, 9, 5)


def test_ler_extrato_ponto_e_virgula(tmp_path):
    arquivo = tmp_path / "e.csv"
    arquivo.write_text("data;descricao;valor\n01/01/2026;Mercado;-10,50\n\n", encoding="utf-8")
    transacoes = ler_extrato(arquivo)
    assert len(transacoes) == 1
    assert transacoes[0].valor == Decimal("-10.50")
    assert transacoes[0].eh_gasto


def test_ler_extrato_virgula_e_cabecalho_maiusculo(tmp_path):
    arquivo = tmp_path / "e.csv"
    arquivo.write_text("Data,Descricao,Valor\n2026-02-01,Salario,3200.00\n", encoding="utf-8")
    transacoes = ler_extrato(arquivo)
    assert transacoes[0].mes == "2026-02"
    assert not transacoes[0].eh_gasto


def test_ler_extrato_coluna_faltando(tmp_path):
    arquivo = tmp_path / "e.csv"
    arquivo.write_text("data;valor\n01/01/2026;-10\n", encoding="utf-8")
    with pytest.raises(ErroDeLeitura, match="descricao"):
        ler_extrato(arquivo)


def test_ler_extrato_linha_invalida_indica_numero(tmp_path):
    arquivo = tmp_path / "e.csv"
    arquivo.write_text("data;descricao;valor\n01/01/2026;A;-1\n99/99/2026;B;-2\n", encoding="utf-8")
    with pytest.raises(ErroDeLeitura, match="Linha 3"):
        ler_extrato(arquivo)
