import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from gastos.analise import resumir
from gastos.categorizador import Categorizador
from gastos.cli import main
from gastos.leitor import Transacao
from gastos.relatorio import brl, gerar_html

EXEMPLO = Path(__file__).parent.parent / "exemplos" / "extrato.csv"


def t(dia, descricao, valor, categoria="Outros"):
    return Transacao(date(2026, 1, dia), descricao, Decimal(valor), categoria)


def test_categoria_ignora_acentos_e_maiusculas():
    c = Categorizador()
    assert c.categoria_de("FARMÁCIA Nissei") == "Saúde"
    assert c.categoria_de("iFood *Pizzaria") == "Alimentação"
    assert c.categoria_de("Coisa desconhecida") == "Outros"


def test_regra_especifica_vence_generica():
    c = Categorizador()
    assert c.categoria_de("Mercado Livre compra") == "Compras"
    assert c.categoria_de("Supermercado Condor") == "Mercado"


def test_regras_personalizadas(tmp_path):
    regras = tmp_path / "r.json"
    regras.write_text(json.dumps({"Pet": ["petz", "racao"]}), encoding="utf-8")
    c = Categorizador.de_arquivo(regras)
    assert c.categoria_de("Petz Loja") == "Pet"
    assert c.categoria_de("Netflix") == "Outros"


def test_resumo_totais_e_ordem():
    transacoes = [
        t(1, "Salário", "1000", "Renda"),
        t(2, "Mercado", "-300", "Mercado"),
        t(3, "Uber", "-50", "Transporte"),
        t(4, "Mercado", "-100", "Mercado"),
    ]
    r = resumir(transacoes, top=2)
    assert r.total_entradas == Decimal("1000")
    assert r.total_gastos == Decimal("450")
    assert r.saldo == Decimal("550")
    assert list(r.por_categoria) == ["Mercado", "Transporte"]
    assert r.por_categoria["Mercado"] == Decimal("400")
    assert [x.valor for x in r.maiores_gastos] == [Decimal("-300"), Decimal("-100")]


def test_alerta_de_limite():
    r = resumir([t(1, "Cinema", "-300", "Lazer")], limites={"Lazer": Decimal("200")})
    assert len(r.alertas) == 1
    assert "Lazer" in r.alertas[0]


def test_brl():
    assert brl(Decimal("1234.5")) == "R$ 1.234,50"


def test_html_escapa_descricao():
    r = resumir([t(1, "<script>x</script>", "-10")])
    html = gerar_html(r)
    assert "<script>x" not in html
    assert "&lt;script&gt;" in html


def test_cli_com_exemplo(tmp_path, capsys):
    destino = tmp_path / "relatorio.html"
    csv_saida = tmp_path / "categorizado.csv"
    codigo = main([str(EXEMPLO), "-o", str(destino), "--exportar-csv", str(csv_saida),
                   "-l", "Lazer=100"])
    assert codigo == 0
    assert destino.exists() and "<svg" in destino.read_text(encoding="utf-8")
    assert "categoria" in csv_saida.read_text(encoding="utf-8").splitlines()[0]
    assert "RESUMO DOS GASTOS" in capsys.readouterr().out


def test_cli_arquivo_inexistente(capsys):
    assert main(["nao_existe.csv"]) == 1
    assert "Erro" in capsys.readouterr().err
