"""Cálculos de resumo sobre as transações categorizadas."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from .leitor import Transacao

ZERO = Decimal("0")


def _brl(valor: Decimal) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


@dataclass
class Resumo:
    total_entradas: Decimal
    total_gastos: Decimal  # valor positivo
    por_categoria: dict[str, Decimal]  # gastos por categoria, do maior para o menor
    por_mes: dict[str, dict[str, Decimal]]  # mes -> {"entradas", "gastos"}
    maiores_gastos: list[Transacao]
    alertas: list[str] = field(default_factory=list)

    @property
    def saldo(self) -> Decimal:
        return self.total_entradas - self.total_gastos


def resumir(
    transacoes: list[Transacao],
    top: int = 5,
    limites: dict[str, Decimal] | None = None,
) -> Resumo:
    entradas = ZERO
    gastos = ZERO
    por_categoria: dict[str, Decimal] = defaultdict(lambda: ZERO)
    por_mes: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"entradas": ZERO, "gastos": ZERO})

    for t in transacoes:
        if t.eh_gasto:
            gastos += -t.valor
            por_categoria[t.categoria] += -t.valor
            por_mes[t.mes]["gastos"] += -t.valor
        else:
            entradas += t.valor
            por_mes[t.mes]["entradas"] += t.valor

    categorias_ordenadas = dict(sorted(por_categoria.items(), key=lambda item: item[1], reverse=True))
    maiores = sorted((t for t in transacoes if t.eh_gasto), key=lambda t: t.valor)[:top]

    alertas = []
    meses = max(len(por_mes), 1)
    for categoria, limite in (limites or {}).items():
        media = por_categoria.get(categoria, ZERO) / meses
        if media > limite:
            alertas.append(
                f"{categoria}: média de {_brl(media)}/mês passou do limite de {_brl(limite)}"
            )

    return Resumo(
        total_entradas=entradas,
        total_gastos=gastos,
        por_categoria=categorias_ordenadas,
        por_mes=dict(sorted(por_mes.items())),
        maiores_gastos=maiores,
        alertas=alertas,
    )
