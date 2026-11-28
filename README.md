# 💰 Analisador de Gastos

![CI](https://github.com/guilhermefdf048-spec/analisador-de-gastos/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Dependências](https://img.shields.io/badge/depend%C3%AAncias-zero-success)

Ferramenta de linha de comando em Python que lê o **extrato do banco em CSV**, **categoriza cada transação automaticamente** (mercado, transporte, assinaturas...) e gera um **relatório HTML com gráficos** mostrando para onde o dinheiro está indo.

Feita só com a biblioteca padrão do Python: não precisa instalar nada para rodar.

![Relatório gerado](docs/relatorio.png)

## ✨ Funcionalidades

- Lê CSV com `;` ou `,`, valores no formato brasileiro (`1.234,56`) ou americano (`1234.56`) e datas `dd/mm/aaaa` ou `aaaa-mm-dd`
- Categoriza por palavras-chave, sem diferenciar acentos ou maiúsculas
- Regras de categoria personalizáveis via arquivo JSON
- Resumo no terminal com entradas, gastos, saldo e percentual por categoria
- Relatório HTML com gráfico de pizza e de barras em SVG (gerado sem bibliotecas externas)
- **Alertas de orçamento**: avisa quando a média mensal de uma categoria passa do limite definido
- Filtro por mês e exportação do extrato já categorizado em CSV
- Mensagens de erro claras, indicando a linha do CSV com problema
- 22 testes automatizados com pytest e CI no GitHub Actions

## 🚀 Como usar

```bash
git clone https://github.com/guilhermefdf048-spec/analisador-de-gastos.git
cd analisador-de-gastos

# Resumo no terminal + relatório HTML
python -m gastos exemplos/extrato.csv -o relatorio.html
```

Saída no terminal:

```
==============================================
  RESUMO DOS GASTOS
==============================================
  Entradas:         R$ 10.350,00
  Gastos:            R$ 6.691,42
  Saldo:             R$ 3.658,58

  Gastos por categoria:
  Moradia         R$ 3.432,10   51.3% ████████████
  Mercado         R$ 1.005,23   15.0% ███
  Compras           R$ 593,20    8.9% ██
  ...
```

### Outras opções

```bash
# Só um mês
python -m gastos extrato.csv --mes 2026-10

# Limites mensais por categoria (gera alertas)
python -m gastos extrato.csv -l "Alimentação=300" -l Lazer=150

# Usar suas próprias categorias
python -m gastos extrato.csv --regras exemplos/regras.json

# Exportar o extrato já categorizado
python -m gastos extrato.csv --exportar-csv saida/categorizado.csv
```

| Opção | Descrição |
|---|---|
| `-o, --html` | Salva o relatório HTML |
| `-m, --mes` | Filtra um mês (`AAAA-MM`) |
| `-l, --limite` | Limite mensal `Categoria=valor` (pode repetir) |
| `-r, --regras` | JSON com categorias personalizadas |
| `--exportar-csv` | Salva as transações categorizadas |

## 📄 Formato do CSV

O arquivo precisa de cabeçalho com as colunas `data`, `descricao` e `valor`. Valores negativos são gastos e positivos são entradas:

```csv
data;descricao;valor
05/09/2026;Salário Empresa XYZ;3.200,00
07/09/2026;Supermercado Condor;-312,45
08/09/2026;iFood *Pizzaria Bella;-58,90
```

A maioria dos bancos permite exportar o extrato em CSV pelo app ou internet banking. Às vezes é só renomear as colunas.

## 🗂️ Estrutura

```
gastos/
├── leitor.py         # leitura e validação do CSV
├── categorizador.py  # regras de categorias
├── analise.py        # totais, agrupamentos e alertas
├── relatorio.py      # saída no terminal e HTML com gráficos SVG
└── cli.py            # interface de linha de comando (argparse)
tests/                # testes com pytest
exemplos/             # extrato e regras de exemplo
```

## 🧪 Testes

```bash
pip install pytest
python -m pytest
```

## 🛠️ Tecnologias

Python 3.10+ · `csv` · `decimal` (sem erro de arredondamento em dinheiro) · `dataclasses` · `argparse` · SVG/HTML/CSS · pytest · GitHub Actions

## 📝 Licença

MIT
