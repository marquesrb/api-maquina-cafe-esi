"""Coordenação de tempo, regras de domínio e transações."""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import TypeVar

from maquina_cafe.dominio import ErroNegocio, Maquina, Pedido, Produto
from maquina_cafe.persistencia import RepositorioSQLite, SessaoSQLite

T = TypeVar("T")


def agora_utc() -> datetime:
    return datetime.now(UTC)


class ServicoMaquina:
    def __init__(self, repositorio: RepositorioSQLite, relogio: Callable[[], datetime] = agora_utc):
        self.repositorio = repositorio
        self.relogio = relogio

    def _operar(self, acao: Callable[[SessaoSQLite, Maquina, datetime], T]) -> T:
        with self.repositorio.transacao() as sessao:
            maquina = sessao.maquina()
            agora = self.relogio().astimezone(UTC)
            pedido = sessao.pedido_em_preparo()
            if pedido and maquina.concluir_vencido(pedido, agora):
                sessao.salvar_pedido(pedido)
            resultado = acao(sessao, maquina, agora)
            sessao.salvar_maquina(maquina)
            return resultado

    def status(self) -> Maquina:
        return self._operar(lambda s, m, a: m)

    def produtos(self) -> tuple[list[Produto], Maquina]:
        return self._operar(lambda s, m, a: (s.produtos(), m))

    def inserir_credito(self, valor: int) -> int:
        return self._operar(lambda s, m, a: m.inserir_credito(valor))

    def troco(self) -> int:
        return self._operar(lambda s, m, a: m.devolver_troco())

    def criar_pedido(self, produto_id: int, acucar: int) -> tuple[Pedido, int]:
        def criar(sessao, maquina, agora):
            pedido = maquina.pedir(sessao.produto(produto_id), acucar, agora)
            sessao.inserir_pedido(pedido)
            return pedido, maquina.credito_centavos

        return self._operar(criar)

    def pedido(self, pedido_id: int) -> Pedido:
        return self._operar(lambda s, m, a: s.pedido(pedido_id))

    def cancelar(self, pedido_id: int) -> tuple[Pedido, int]:
        def cancelar(sessao, maquina, agora):
            pedido = sessao.pedido(pedido_id)
            maquina.cancelar(pedido)
            sessao.salvar_pedido(pedido)
            return pedido, maquina.credito_centavos

        return self._operar(cancelar)

    def manutencao(self, ativa: bool) -> Maquina:
        def mudar(sessao, maquina, agora):
            maquina.manutencao(ativa)
            return maquina

        return self._operar(mudar)

    def limpar(self) -> Maquina:
        def limpar(sessao, maquina, agora):
            maquina.limpar()
            return maquina

        return self._operar(limpar)

    def reabastecer(self, item: str, quantidade: int) -> Maquina:
        def repor(sessao, maquina, agora):
            maquina.reabastecer(item, quantidade)
            return maquina

        return self._operar(repor)

    def alterar_preco(self, produto_id: int, preco: int) -> Produto:
        if type(preco) is not int or not 0 < preco < 10**18:
            raise ErroNegocio("PRECO_INVALIDO", "Preço deve ser positivo, em centavos inteiros.")
        return self._operar(lambda s, m, a: s.alterar_preco(produto_id, preco))

    def relatorio(self, inicio: datetime, fim: datetime) -> dict:
        if inicio.tzinfo is None or fim.tzinfo is None:
            raise ErroNegocio("PERIODO_INVALIDO", "Informe datas com fuso horário.")
        inicio, fim = inicio.astimezone(UTC), fim.astimezone(UTC)
        if inicio >= fim:
            raise ErroNegocio("PERIODO_INVALIDO", "O início deve anteceder o fim do período.")

        def consultar(sessao, maquina, agora):
            por_produto = {
                p.id: {
                    "produtoId": p.id,
                    "produto": p.nome,
                    "quantidade": 0,
                    "faturamentoCentavos": 0,
                }
                for p in sessao.produtos()
            }
            vendas = sessao.vendas(inicio, fim)
            for pedido in vendas:
                linha = por_produto[pedido.produto_id]
                linha["quantidade"] += 1
                linha["faturamentoCentavos"] += pedido.preco_centavos
            return {
                "inicio": inicio,
                "fim": fim,
                "quantidade": len(vendas),
                "faturamentoCentavos": sum(p.preco_centavos for p in vendas),
                "porBebida": list(por_produto.values()),
            }

        return self._operar(consultar)
