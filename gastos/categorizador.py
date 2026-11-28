"""Categoriza transações por palavras-chave na descrição."""

from __future__ import annotations

import json
import unicodedata
from dataclasses import replace
from pathlib import Path

from .leitor import Transacao

REGRAS_PADRAO: dict[str, list[str]] = {
    # A ordem importa: regras mais específicas primeiro ("mercado livre" antes de "mercado").
    "Compras": ["amazon", "mercado livre", "shopee", "magalu", "americanas"],
    "Alimentação": ["ifood", "restaurante", "lanchonete", "padaria", "pizzaria", "burger", "rappi"],
    "Mercado": ["mercado", "supermercado", "atacadao", "assai", "carrefour", "hortifruti"],
    "Transporte": ["uber", "99app", "posto", "combustivel", "estacionamento", "metro", "onibus"],
    "Assinaturas": ["netflix", "spotify", "prime video", "disney", "youtube premium", "xbox", "playstation"],
    "Saúde": ["farmacia", "drogaria", "droga raia", "consulta", "laboratorio", "academia"],
    "Moradia": ["aluguel", "condominio", "energia", "copel", "agua", "sanepar", "internet", "vivo", "claro"],
    "Educação": ["curso", "udemy", "alura", "livraria", "faculdade"],
    "Lazer": ["cinema", "steam", "roblox", "show", "ingresso", "bar "],
    "Renda": ["salario", "pix recebido", "transferencia recebida", "freela"],
}


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para comparar 'Farmácia' com 'farmacia'."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower()


class Categorizador:
    def __init__(self, regras: dict[str, list[str]] | None = None):
        regras = regras if regras is not None else REGRAS_PADRAO
        self.regras = {cat: [normalizar(p) for p in palavras] for cat, palavras in regras.items()}

    @classmethod
    def de_arquivo(cls, caminho: str | Path) -> "Categorizador":
        """Carrega regras personalizadas de um JSON {"Categoria": ["palavra", ...]}."""
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
        if not isinstance(dados, dict) or not all(isinstance(v, list) for v in dados.values()):
            raise ValueError("O arquivo de regras deve ser um objeto JSON de listas.")
        return cls(dados)

    def categoria_de(self, descricao: str) -> str:
        alvo = normalizar(descricao)
        for categoria, palavras in self.regras.items():
            if any(p in alvo for p in palavras):
                return categoria
        return "Outros"

    def aplicar(self, transacoes: list[Transacao]) -> list[Transacao]:
        return [replace(t, categoria=self.categoria_de(t.descricao)) for t in transacoes]
