"""Regras da máquina, independentes de HTTP, banco e relógio do sistema."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum


class ErroNegocio(Exception):
    """Falha esperada, identificada por código estável e mensagem para o cliente."""

    def __init__(self, codigo: str, mensagem: str, status_http: int = 400):
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.status_http = status_http


class Estado(StrEnum):
    PRONTA = "PRONTA"
    PREPARANDO = "PREPARANDO"
    AGUARDANDO_LIMPEZA = "AGUARDANDO_LIMPEZA"
    MANUTENCAO = "MANUTENCAO"


class StatusPedido(StrEnum):
    EM_PREPARO = "EM_PREPARO"
    CONCLUIDO = "CONCLUIDO"
    CANCELADO = "CANCELADO"


@dataclass(frozen=True)
class Reservatorio:
    capacidade: int
    alerta: int
    unidade: str


RESERVATORIOS = {
    "agua": Reservatorio(2000, 400, "ml"),
    "cafe": Reservatorio(500, 100, "g"),
    "leite": Reservatorio(1000, 200, "ml"),
    "chocolate": Reservatorio(400, 80, "g"),
    "acucar": Reservatorio(300, 60, "g"),
    "copos": Reservatorio(50, 10, "unidades"),
}
CREDITOS_ACEITOS = frozenset({50, 100, 200, 500, 1000, 2000})
LIMITE_CREDITO = 5000
LIMITE_PREPAROS = 30


@dataclass(frozen=True)
class Produto:
    id: int
    nome: str
    preco_centavos: int
    preparo_segundos: int
    receita: tuple[int, int, int, int]

    def consumo(self, acucar: int) -> dict[str, int]:
        validar_acucar(acucar)
        agua, cafe, leite, chocolate = self.receita
        return dict(
            agua=agua, cafe=cafe, leite=leite, chocolate=chocolate, acucar=acucar * 5, copos=1
        )


CARDAPIO = {
    1: Produto(1, "Café expresso", 400, 5, (40, 8, 0, 0)),
    2: Produto(2, "Café longo", 450, 8, (120, 8, 0, 0)),
    3: Produto(3, "Café com leite", 600, 10, (40, 8, 150, 0)),
    4: Produto(4, "Cappuccino", 650, 12, (40, 8, 100, 5)),
    5: Produto(5, "Chocolate quente", 700, 12, (50, 0, 120, 30)),
}


def validar_acucar(acucar: int) -> None:
    if type(acucar) is not int or not 0 <= acucar <= 3:
        raise ErroNegocio("ACUCAR_INVALIDO", "Açúcar deve ser um inteiro entre 0 e 3.")


@dataclass
class Estoque:
    niveis: dict[str, int] = field(
        default_factory=lambda: {item: r.capacidade for item, r in RESERVATORIOS.items()}
    )

    def suficiente(self, consumo: dict[str, int]) -> bool:
        return all(self.niveis[item] >= quantidade for item, quantidade in consumo.items())

    def consumir(self, consumo: dict[str, int]) -> None:
        if not self.suficiente(consumo):
            raise ErroNegocio("ESTOQUE_INSUFICIENTE", "Ingredientes ou copo insuficientes.", 409)
        for item, quantidade in consumo.items():
            self.niveis[item] -= quantidade

    def reabastecer(self, item: str, quantidade: int) -> None:
        if item not in RESERVATORIOS:
            raise ErroNegocio("ITEM_INEXISTENTE", "Reservatório inexistente.", 404)
        if type(quantidade) is not int or quantidade <= 0:
            raise ErroNegocio("QUANTIDADE_INVALIDA", "Quantidade deve ser um inteiro positivo.")
        if self.niveis[item] + quantidade > RESERVATORIOS[item].capacidade:
            raise ErroNegocio("CAPACIDADE_EXCEDIDA", "A reposição excede a capacidade.", 422)
        self.niveis[item] += quantidade


@dataclass
class Pedido:
    id: int
    produto_id: int
    produto_nome: str
    acucar: int
    preco_centavos: int
    criado_em: datetime
    previsao_termino: datetime
    status: StatusPedido = StatusPedido.EM_PREPARO
    concluido_em: datetime | None = None


@dataclass
class Maquina:
    credito_centavos: int = 0
    estado: Estado = Estado.PRONTA
    preparos_desde_limpeza: int = 0
    estoque: Estoque = field(default_factory=Estoque)

    def exigir_pronta(self) -> None:
        if self.estado in (Estado.MANUTENCAO, Estado.AGUARDANDO_LIMPEZA):
            raise ErroNegocio(
                "MAQUINA_BLOQUEADA", "Máquina em manutenção ou aguardando limpeza.", 503
            )
        if self.estado == Estado.PREPARANDO:
            raise ErroNegocio("MAQUINA_OCUPADA", "A máquina está preparando outra bebida.", 409)

    def inserir_credito(self, valor: int) -> int:
        self.exigir_pronta()
        if valor not in CREDITOS_ACEITOS:
            raise ErroNegocio("VALOR_NAO_ACEITO", "Denominação de crédito não aceita.")
        if self.credito_centavos + valor > LIMITE_CREDITO:
            raise ErroNegocio("LIMITE_CREDITO", "O crédito não pode ultrapassar R$ 50,00.")
        self.credito_centavos += valor
        return self.credito_centavos

    def devolver_troco(self) -> int:
        devolvido = self.credito_centavos
        self.credito_centavos = 0
        return devolvido

    def pedir(self, produto: Produto, acucar: int, agora: datetime) -> Pedido:
        self.exigir_pronta()
        consumo = produto.consumo(acucar)
        if self.credito_centavos < produto.preco_centavos:
            raise ErroNegocio("CREDITO_INSUFICIENTE", "Crédito insuficiente para esta bebida.", 402)
        self.estoque.consumir(consumo)
        self.credito_centavos -= produto.preco_centavos
        self.estado = Estado.PREPARANDO
        return Pedido(
            0,
            produto.id,
            produto.nome,
            acucar,
            produto.preco_centavos,
            agora,
            agora + timedelta(seconds=produto.preparo_segundos),
        )

    def concluir_vencido(self, pedido: Pedido, agora: datetime) -> bool:
        if pedido.status != StatusPedido.EM_PREPARO or agora < pedido.previsao_termino:
            return False
        pedido.status = StatusPedido.CONCLUIDO
        pedido.concluido_em = pedido.previsao_termino
        self.preparos_desde_limpeza += 1
        self.estado = (
            Estado.AGUARDANDO_LIMPEZA
            if self.preparos_desde_limpeza >= LIMITE_PREPAROS
            else Estado.PRONTA
        )
        return True

    def cancelar(self, pedido: Pedido) -> None:
        if pedido.status != StatusPedido.EM_PREPARO:
            raise ErroNegocio(
                "CANCELAMENTO_INVALIDO", "Somente pedidos em preparo podem ser cancelados.", 409
            )
        pedido.status = StatusPedido.CANCELADO
        self.credito_centavos += pedido.preco_centavos
        self.estado = Estado.PRONTA

    def manutencao(self, ativa: bool) -> None:
        permitidos = (Estado.PRONTA, Estado.AGUARDANDO_LIMPEZA)
        if ativa and self.estado in permitidos:
            self.estado = Estado.MANUTENCAO
        elif not ativa and self.estado == Estado.MANUTENCAO:
            self.estado = (
                Estado.AGUARDANDO_LIMPEZA
                if self.preparos_desde_limpeza >= LIMITE_PREPAROS
                else Estado.PRONTA
            )
        else:
            raise ErroNegocio("MANUTENCAO_INVALIDA", "Transição de manutenção não permitida.", 409)

    def exigir_manutencao(self) -> None:
        if self.estado != Estado.MANUTENCAO:
            raise ErroNegocio("MANUTENCAO_NECESSARIA", "Esta operação exige manutenção.", 409)

    def limpar(self) -> None:
        self.exigir_manutencao()
        self.preparos_desde_limpeza = 0

    def reabastecer(self, item: str, quantidade: int) -> None:
        self.exigir_manutencao()
        self.estoque.reabastecer(item, quantidade)
