"""Gera o resumo no terminal e um relatório HTML com gráficos em SVG (sem dependências)."""

from __future__ import annotations

import math
from datetime import datetime
from decimal import Decimal
from html import escape
from pathlib import Path

from .analise import Resumo

CORES = ["#2563eb", "#f97316", "#16a34a", "#dc2626", "#9333ea",
         "#0891b2", "#ca8a04", "#db2777", "#4b5563", "#65a30d"]


def brl(valor: Decimal) -> str:
    """Formata no padrão brasileiro: R$ 1.234,56"""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


# ---------- Terminal ----------

def texto_terminal(resumo: Resumo) -> str:
    linhas = [
        "=" * 46,
        "  RESUMO DOS GASTOS",
        "=" * 46,
        f"  Entradas: {brl(resumo.total_entradas):>20}",
        f"  Gastos:   {brl(resumo.total_gastos):>20}",
        f"  Saldo:    {brl(resumo.saldo):>20}",
        "",
        "  Gastos por categoria:",
    ]
    total = resumo.total_gastos or Decimal(1)
    for categoria, valor in resumo.por_categoria.items():
        pct = valor / total * 100
        barra = "█" * int(pct // 4)
        linhas.append(f"  {categoria:<13} {brl(valor):>13}  {pct:5.1f}% {barra}")
    if resumo.alertas:
        linhas += ["", "  ⚠ Alertas:"] + [f"    - {a}" for a in resumo.alertas]
    linhas.append("=" * 46)
    return "\n".join(linhas)


# ---------- SVG ----------

def _svg_pizza(por_categoria: dict[str, Decimal], tamanho: int = 260) -> str:
    total = float(sum(por_categoria.values()))
    if total == 0:
        return "<p>Sem gastos no período.</p>"
    raio, centro = tamanho / 2 - 4, tamanho / 2
    partes, angulo = [], -math.pi / 2
    for i, valor in enumerate(por_categoria.values()):
        fracao = float(valor) / total
        cor = CORES[i % len(CORES)]
        if fracao >= 0.9999:
            partes.append(f'<circle cx="{centro}" cy="{centro}" r="{raio}" fill="{cor}"/>')
            break
        fim = angulo + fracao * 2 * math.pi
        x1, y1 = centro + raio * math.cos(angulo), centro + raio * math.sin(angulo)
        x2, y2 = centro + raio * math.cos(fim), centro + raio * math.sin(fim)
        arco_grande = 1 if fracao > 0.5 else 0
        partes.append(
            f'<path d="M{centro},{centro} L{x1:.2f},{y1:.2f} '
            f'A{raio},{raio} 0 {arco_grande},1 {x2:.2f},{y2:.2f} Z" fill="{cor}" '
            f'stroke="#fff" stroke-width="2"/>'
        )
        angulo = fim
    return (f'<svg viewBox="0 0 {tamanho} {tamanho}" width="{tamanho}" role="img" '
            f'aria-label="Gastos por categoria">{"".join(partes)}</svg>')


def _svg_barras_mes(por_mes: dict[str, dict[str, Decimal]]) -> str:
    if not por_mes:
        return "<p>Sem dados.</p>"
    largura, altura, margem = 560, 240, 30
    maximo = float(max(max(v["entradas"], v["gastos"]) for v in por_mes.values())) or 1.0
    grupo = (largura - margem) / len(por_mes)
    barra = min(grupo / 3, 40)
    elementos = []
    for i, (mes, valores) in enumerate(por_mes.items()):
        x = margem + i * grupo + (grupo - 2 * barra) / 2
        for j, (chave, cor) in enumerate((("entradas", "#16a34a"), ("gastos", "#dc2626"))):
            h = float(valores[chave]) / maximo * (altura - 50)
            elementos.append(
                f'<rect x="{x + j * barra:.1f}" y="{altura - 25 - h:.1f}" width="{barra - 2:.1f}" '
                f'height="{h:.1f}" fill="{cor}" rx="3"><title>{chave}: {brl(valores[chave])}</title></rect>'
            )
        rotulo = datetime.strptime(mes, "%Y-%m").strftime("%m/%Y")
        elementos.append(
            f'<text x="{x + barra:.1f}" y="{altura - 8}" text-anchor="middle" font-size="12">{rotulo}</text>'
        )
    elementos.append(f'<line x1="{margem}" y1="{altura - 25}" x2="{largura}" y2="{altura - 25}" stroke="#94a3b8"/>')
    return (f'<svg viewBox="0 0 {largura} {altura}" width="100%" role="img" '
            f'aria-label="Entradas e gastos por mês">{"".join(elementos)}</svg>')


# ---------- HTML ----------

def gerar_html(resumo: Resumo, titulo: str = "Relatório de Gastos") -> str:
    total = resumo.total_gastos or Decimal(1)
    legenda = "".join(
        f'<li><span class="cor" style="background:{CORES[i % len(CORES)]}"></span>'
        f'{escape(cat)} <strong>{brl(v)}</strong> <small>({v / total * 100:.1f}%)</small></li>'
        for i, (cat, v) in enumerate(resumo.por_categoria.items())
    )
    maiores = "".join(
        f"<tr><td>{t.data:%d/%m/%Y}</td><td>{escape(t.descricao)}</td>"
        f"<td>{escape(t.categoria)}</td><td class='num'>{brl(-t.valor)}</td></tr>"
        for t in resumo.maiores_gastos
    )
    alertas = "".join(f"<li>{escape(a)}</li>" for a in resumo.alertas)
    bloco_alertas = f'<section class="alerta"><h2>⚠ Alertas</h2><ul>{alertas}</ul></section>' if alertas else ""
    cor_saldo = "pos" if resumo.saldo >= 0 else "neg"

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)}</title>
<style>
  body {{ font-family: system-ui, sans-serif; background:#f1f5f9; color:#0f172a; margin:0; padding:24px; }}
  main {{ max-width: 920px; margin: auto; }}
  h1 {{ margin-top:0; }}
  .cards {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:16px; }}
  .card, section {{ background:#fff; border-radius:12px; padding:20px; box-shadow:0 1px 3px #0001; }}
  section {{ margin-top:20px; }}
  .card span {{ display:block; color:#64748b; font-size:14px; }}
  .card strong {{ font-size:26px; }}
  .pos {{ color:#16a34a; }} .neg {{ color:#dc2626; }}
  .pizza {{ display:flex; gap:24px; align-items:center; flex-wrap:wrap; }}
  .pizza ul {{ list-style:none; padding:0; margin:0; }}
  .pizza li {{ margin:6px 0; }}
  .cor {{ display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:8px; }}
  table {{ width:100%; border-collapse:collapse; }}
  th, td {{ text-align:left; padding:8px; border-bottom:1px solid #e2e8f0; }}
  .num {{ text-align:right; }}
  .alerta {{ border-left:4px solid #f97316; }}
  footer {{ color:#64748b; font-size:13px; margin-top:24px; text-align:center; }}
</style>
</head>
<body>
<main>
  <h1>{escape(titulo)}</h1>
  <div class="cards">
    <div class="card"><span>Entradas</span><strong class="pos">{brl(resumo.total_entradas)}</strong></div>
    <div class="card"><span>Gastos</span><strong class="neg">{brl(resumo.total_gastos)}</strong></div>
    <div class="card"><span>Saldo</span><strong class="{cor_saldo}">{brl(resumo.saldo)}</strong></div>
  </div>
  {bloco_alertas}
  <section>
    <h2>Gastos por categoria</h2>
    <div class="pizza">{_svg_pizza(resumo.por_categoria)}<ul>{legenda}</ul></div>
  </section>
  <section>
    <h2>Entradas x gastos por mês</h2>
    <p><span class="cor" style="background:#16a34a"></span>Entradas
       &nbsp; <span class="cor" style="background:#dc2626"></span>Gastos</p>
    {_svg_barras_mes(resumo.por_mes)}
  </section>
  <section>
    <h2>Maiores gastos</h2>
    <table>
      <thead><tr><th>Data</th><th>Descrição</th><th>Categoria</th><th class="num">Valor</th></tr></thead>
      <tbody>{maiores}</tbody>
    </table>
  </section>
  <footer>Gerado em {datetime.now():%d/%m/%Y %H:%M} pelo Analisador de Gastos</footer>
</main>
</body>
</html>
"""


def salvar_html(resumo: Resumo, destino: str | Path, titulo: str = "Relatório de Gastos") -> Path:
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(gerar_html(resumo, titulo), encoding="utf-8")
    return destino
