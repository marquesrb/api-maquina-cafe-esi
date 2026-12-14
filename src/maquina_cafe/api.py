"""Contratos HTTP e conversão de respostas; regras de negócio ficam no domínio."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator

from maquina_cafe.dominio import RESERVATORIOS, ErroNegocio, Estado, Maquina, Pedido, StatusPedido
from maquina_cafe.seguranca import Autenticacao
from maquina_cafe.servico import ServicoMaquina

Dinheiro = Annotated[Decimal, Field(gt=0, decimal_places=2, max_digits=18, allow_inf_nan=False)]
Id = Annotated[int, Field(gt=0)]
Item = Literal["agua", "cafe", "leite", "chocolate", "acucar", "copos"]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EntradaMonetaria(Entrada):
    @field_validator("*", mode="before")
    @classmethod
    def exigir_numero(cls, valor):
        if isinstance(valor, bool) or not isinstance(valor, (int, float, Decimal)):
            raise ValueError("Informe um número monetário com até duas casas decimais.")
        return valor


class CreditoEntrada(EntradaMonetaria):
    valor: Dinheiro


class PrecoEntrada(EntradaMonetaria):
    preco: Dinheiro


class PedidoEntrada(Entrada):
    produtoId: Annotated[int, Field(strict=True, gt=0)]
    acucar: Annotated[int, Field(strict=True, ge=0, le=3)] = 0


class LoginEntrada(Entrada):
    usuario: Annotated[str, Field(min_length=1, max_length=128)]
    senha: Annotated[str, Field(min_length=1, max_length=256)]


class ReabastecerEntrada(Entrada):
    item: Item
    quantidade: Annotated[int, Field(strict=True, gt=0)]


class ManutencaoEntrada(Entrada):
    ativa: Annotated[bool, Field(strict=True)]


class ErroSaida(BaseModel):
    erro: str
    mensagem: str


class ProdutoSaida(BaseModel):
    id: int
    nome: str
    preco: float
    tempoPreparo: int
    disponivel: bool


class StatusSaida(BaseModel):
    estado: Estado
    credito: float
    preparosDesdeLimpeza: int


class CreditoSaida(BaseModel):
    credito: float


class TrocoSaida(CreditoSaida):
    valorDevolvido: float


class PedidoSaida(BaseModel):
    id: int
    produtoId: int
    produto: str
    acucar: int
    status: StatusPedido
    preco: float
    criadoEm: datetime
    previsaoTermino: datetime
    concluidoEm: datetime | None = None
    creditoRestante: float | None = None


class ReservatorioSaida(BaseModel):
    item: str
    atual: int
    capacidade: int
    unidade: str
    nivelBaixo: bool


class EstoqueSaida(BaseModel):
    reservatorios: list[ReservatorioSaida]


class LoginSaida(BaseModel):
    token: str
    tipo: str = "bearer"
    expiraEmSegundos: int = 3600


class PrecoSaida(BaseModel):
    id: int
    preco: float


class VendaSaida(BaseModel):
    produtoId: int
    produto: str
    quantidade: int
    faturamento: float


class RelatorioSaida(BaseModel):
    inicio: datetime
    fim: datetime
    quantidade: int
    faturamento: float
    porBebida: list[VendaSaida]


def _servico(request: Request) -> ServicoMaquina:
    return request.app.state.servico


def _autenticacao(request: Request) -> Autenticacao:
    return request.app.state.autenticacao


bearer = HTTPBearer(auto_error=False)


def _operador(
    credencial: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    autenticacao: Annotated[Autenticacao, Depends(_autenticacao)],
) -> None:
    if credencial is None:
        raise ErroNegocio("NAO_AUTORIZADO", "Token ausente ou inválido.", 401)
    autenticacao.validar(credencial.credentials)


Servico = Annotated[ServicoMaquina, Depends(_servico)]


def _status(maquina: Maquina) -> dict:
    return {
        "estado": maquina.estado,
        "credito": maquina.credito_centavos / 100,
        "preparosDesdeLimpeza": maquina.preparos_desde_limpeza,
    }


def _pedido(pedido: Pedido, credito: int | None = None) -> dict:
    return {
        "id": pedido.id,
        "produtoId": pedido.produto_id,
        "produto": pedido.produto_nome,
        "acucar": pedido.acucar,
        "status": pedido.status,
        "preco": pedido.preco_centavos / 100,
        "criadoEm": pedido.criado_em,
        "previsaoTermino": pedido.previsao_termino,
        "concluidoEm": pedido.concluido_em,
        "creditoRestante": credito / 100 if credito is not None else None,
    }


def _estoque(maquina: Maquina) -> dict:
    return {
        "reservatorios": [
            {
                "item": item,
                "atual": maquina.estoque.niveis[item],
                "capacidade": r.capacidade,
                "unidade": r.unidade,
                "nivelBaixo": maquina.estoque.niveis[item] < r.alerta,
            }
            for item, r in RESERVATORIOS.items()
        ]
    }


def _registrar_cliente(cliente: APIRouter) -> None:
    @cliente.get("/produtos", response_model=list[ProdutoSaida], summary="Consultar o cardápio")
    def produtos(servico: Servico):
        produtos, maquina = servico.produtos()
        return [
            {
                "id": p.id,
                "nome": p.nome,
                "preco": p.preco_centavos / 100,
                "tempoPreparo": p.preparo_segundos,
                "disponivel": maquina.estoque.suficiente(p.consumo(0)),
            }
            for p in produtos
        ]

    @cliente.get("/status", response_model=StatusSaida, summary="Consultar estado e crédito")
    def status(servico: Servico):
        return _status(servico.status())

    @cliente.post("/credito", response_model=CreditoSaida, summary="Inserir uma denominação aceita")
    def credito(entrada: CreditoEntrada, servico: Servico):
        return {"credito": servico.inserir_credito(int(entrada.valor * 100)) / 100}

    @cliente.post("/troco", response_model=TrocoSaida, summary="Devolver todo o crédito")
    def troco(servico: Servico):
        return {"valorDevolvido": servico.troco() / 100, "credito": 0}

    @cliente.post(
        "/pedidos",
        status_code=201,
        response_model=PedidoSaida,
        response_model_exclude_none=True,
        summary="Comprar uma bebida",
    )
    def criar_pedido(entrada: PedidoEntrada, servico: Servico):
        pedido, restante = servico.criar_pedido(entrada.produtoId, entrada.acucar)
        return _pedido(pedido, restante)

    @cliente.get(
        "/pedidos/{pedido_id}",
        response_model=PedidoSaida,
        response_model_exclude_none=True,
        summary="Consultar um pedido",
    )
    def pedido(pedido_id: Id, servico: Servico):
        return _pedido(servico.pedido(pedido_id))

    @cliente.post(
        "/pedidos/{pedido_id}/cancelar",
        response_model=PedidoSaida,
        response_model_exclude_none=True,
        summary="Cancelar um pedido em preparo",
    )
    def cancelar(pedido_id: Id, servico: Servico):
        pedido, restante = servico.cancelar(pedido_id)
        return _pedido(pedido, restante)


def _registrar_operador(app: FastAPI, operador: APIRouter) -> None:
    @app.post(
        "/operador/login",
        tags=["Operador"],
        response_model=LoginSaida,
        summary="Autenticar o operador",
    )
    def login(entrada: LoginEntrada, auth: Annotated[Autenticacao, Depends(_autenticacao)]):
        return {"token": auth.login(entrada.usuario, entrada.senha)}

    @operador.get(
        "/estoque", response_model=EstoqueSaida, summary="Consultar reservatórios e alertas"
    )
    def estoque(servico: Servico):
        return _estoque(servico.status())

    @operador.post(
        "/estoque/reabastecer",
        response_model=EstoqueSaida,
        summary="Repor um reservatório em manutenção",
    )
    def reabastecer(entrada: ReabastecerEntrada, servico: Servico):
        return _estoque(servico.reabastecer(entrada.item, entrada.quantidade))

    @operador.put(
        "/produtos/{produto_id}/preco",
        response_model=PrecoSaida,
        summary="Alterar o preço de uma bebida",
    )
    def preco(produto_id: Id, entrada: PrecoEntrada, servico: Servico):
        produto = servico.alterar_preco(produto_id, int(entrada.preco * 100))
        return {"id": produto.id, "preco": produto.preco_centavos / 100}

    @operador.post(
        "/manutencao", response_model=StatusSaida, summary="Entrar ou sair da manutenção"
    )
    def manutencao(entrada: ManutencaoEntrada, servico: Servico):
        return _status(servico.manutencao(entrada.ativa))

    @operador.post(
        "/limpeza", response_model=StatusSaida, summary="Registrar limpeza em manutenção"
    )
    def limpeza(servico: Servico):
        return _status(servico.limpar())

    @operador.get(
        "/relatorio",
        response_model=RelatorioSaida,
        summary="Consultar vendas concluídas no intervalo [início, fim)",
    )
    def relatorio(inicio: datetime, fim: datetime, servico: Servico):
        dados = servico.relatorio(inicio, fim)
        dados["faturamento"] = dados.pop("faturamentoCentavos") / 100
        for linha in dados["porBebida"]:
            linha["faturamento"] = linha.pop("faturamentoCentavos") / 100
        return dados


def registrar_rotas(app: FastAPI) -> None:
    cliente = APIRouter(tags=["Cliente"])
    operador = APIRouter(prefix="/operador", tags=["Operador"], dependencies=[Depends(_operador)])
    _registrar_cliente(cliente)
    _registrar_operador(app, operador)
    app.include_router(cliente)
    app.include_router(operador)
