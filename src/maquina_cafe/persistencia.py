"""Acesso SQLite isolado das regras; cada operação usa uma transação própria."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from maquina_cafe.dominio import (
    CARDAPIO,
    RESERVATORIOS,
    ErroNegocio,
    Estado,
    Estoque,
    Maquina,
    Pedido,
    Produto,
    StatusPedido,
)


def _pedido(linha: sqlite3.Row) -> Pedido:
    return Pedido(
        id=linha["id"],
        produto_id=linha["produto_id"],
        produto_nome=linha["produto_nome"],
        acucar=linha["acucar"],
        preco_centavos=linha["preco"],
        criado_em=datetime.fromisoformat(linha["criado_em"]),
        previsao_termino=datetime.fromisoformat(linha["previsao_termino"]),
        status=StatusPedido(linha["status"]),
        concluido_em=(
            datetime.fromisoformat(linha["concluido_em"]) if linha["concluido_em"] else None
        ),
    )


class SessaoSQLite:
    """Operações de dados disponíveis dentro de uma transação do repositório."""

    def __init__(self, conexao: sqlite3.Connection):
        self.conexao = conexao

    def maquina(self) -> Maquina:
        linha = self.conexao.execute("SELECT * FROM maquina WHERE id = 1").fetchone()
        niveis = dict(self.conexao.execute("SELECT item, quantidade FROM estoque"))
        return Maquina(
            linha["credito"], Estado(linha["estado"]), linha["preparos"], Estoque(niveis)
        )

    def salvar_maquina(self, maquina: Maquina) -> None:
        self.conexao.execute(
            "UPDATE maquina SET credito = ?, estado = ?, preparos = ? WHERE id = 1",
            (maquina.credito_centavos, maquina.estado, maquina.preparos_desde_limpeza),
        )
        self.conexao.executemany(
            "UPDATE estoque SET quantidade = ? WHERE item = ?",
            [(quantidade, item) for item, quantidade in maquina.estoque.niveis.items()],
        )

    def produtos(self) -> list[Produto]:
        return [
            replace(CARDAPIO[r["id"]], preco_centavos=r["preco"])
            for r in self.conexao.execute("SELECT id, preco FROM produtos ORDER BY id")
        ]

    def produto(self, produto_id: int) -> Produto:
        linha = self.conexao.execute(
            "SELECT preco FROM produtos WHERE id = ?", (produto_id,)
        ).fetchone()
        if linha is None:
            raise ErroNegocio("PRODUTO_INEXISTENTE", "Bebida inexistente.", 404)
        return replace(CARDAPIO[produto_id], preco_centavos=linha["preco"])

    def alterar_preco(self, produto_id: int, preco: int) -> Produto:
        produto = self.produto(produto_id)
        self.conexao.execute("UPDATE produtos SET preco = ? WHERE id = ?", (preco, produto_id))
        return replace(produto, preco_centavos=preco)

    def inserir_pedido(self, pedido: Pedido) -> None:
        cursor = self.conexao.execute(
            "INSERT INTO pedidos (produto_id, produto_nome, acucar, preco, criado_em, "
            "previsao_termino, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                pedido.produto_id,
                pedido.produto_nome,
                pedido.acucar,
                pedido.preco_centavos,
                pedido.criado_em.isoformat(),
                pedido.previsao_termino.isoformat(),
                pedido.status,
            ),
        )
        pedido.id = cursor.lastrowid

    def pedido(self, pedido_id: int) -> Pedido:
        linha = self.conexao.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        if linha is None:
            raise ErroNegocio("PEDIDO_INEXISTENTE", "Pedido inexistente.", 404)
        return _pedido(linha)

    def pedido_em_preparo(self) -> Pedido | None:
        linha = self.conexao.execute("SELECT * FROM pedidos WHERE status = 'EM_PREPARO'").fetchone()
        return _pedido(linha) if linha else None

    def salvar_pedido(self, pedido: Pedido) -> None:
        self.conexao.execute(
            "UPDATE pedidos SET status = ?, concluido_em = ? WHERE id = ?",
            (
                pedido.status,
                pedido.concluido_em.isoformat() if pedido.concluido_em else None,
                pedido.id,
            ),
        )

    def vendas(self, inicio: datetime, fim: datetime) -> list[Pedido]:
        linhas = self.conexao.execute(
            "SELECT * FROM pedidos WHERE status = 'CONCLUIDO' "
            "AND concluido_em >= ? AND concluido_em < ? ORDER BY id",
            (inicio.isoformat(), fim.isoformat()),
        )
        return [_pedido(linha) for linha in linhas]


class RepositorioSQLite:
    def __init__(self, caminho: str | Path):
        self.caminho = Path(caminho)

    def _conectar(self) -> sqlite3.Connection:
        conexao = sqlite3.connect(self.caminho, timeout=15, isolation_level=None)
        conexao.row_factory = sqlite3.Row
        conexao.execute("PRAGMA foreign_keys = ON")
        return conexao

    def inicializar(self) -> None:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        conexao = self._conectar()
        try:
            conexao.executescript(
                Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
            )
            conexao.execute("BEGIN IMMEDIATE")
            conexao.execute("INSERT OR IGNORE INTO maquina VALUES (1, 0, 'PRONTA', 0)")
            conexao.executemany(
                "INSERT OR IGNORE INTO estoque VALUES (?, ?, ?)",
                [(i, r.capacidade, r.capacidade) for i, r in RESERVATORIOS.items()],
            )
            conexao.executemany(
                "INSERT OR IGNORE INTO produtos VALUES (?, ?)",
                [(p.id, p.preco_centavos) for p in CARDAPIO.values()],
            )
            conexao.commit()
        finally:
            conexao.close()

    @contextmanager
    def transacao(self) -> Iterator[SessaoSQLite]:
        conexao = self._conectar()
        try:
            # O bloqueio precede a leitura para impedir atualizações perdidas entre requisições.
            conexao.execute("BEGIN IMMEDIATE")
            yield SessaoSQLite(conexao)
            conexao.commit()
        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()
