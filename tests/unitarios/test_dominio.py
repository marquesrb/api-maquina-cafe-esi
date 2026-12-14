import pytest

from maquina_cafe.dominio import (
    CARDAPIO,
    RESERVATORIOS,
    ErroNegocio,
    Estado,
    Maquina,
    StatusPedido,
)


@pytest.mark.parametrize("valor", [50, 100, 200, 500, 1000, 2000])
def test_todas_as_denominacoes_validas(valor):
    assert Maquina().inserir_credito(valor) == valor


@pytest.mark.parametrize("valor", [-50, 0, 25, 51, 300, 5000])
def test_credito_invalido_nao_altera_saldo(valor):
    maquina = Maquina()
    with pytest.raises(ErroNegocio, match="não aceita"):
        maquina.inserir_credito(valor)
    assert maquina.credito_centavos == 0


def test_limite_credito_exato_e_acima():
    maquina = Maquina(credito_centavos=4950)
    assert maquina.inserir_credito(50) == 5000
    with pytest.raises(ErroNegocio, match="ultrapassar"):
        maquina.inserir_credito(50)
    assert maquina.credito_centavos == 5000


@pytest.mark.parametrize("estado", list(Estado))
def test_troco_disponivel_em_todos_os_estados(estado):
    maquina = Maquina(credito_centavos=350, estado=estado)
    assert maquina.devolver_troco() == 350
    assert maquina.devolver_troco() == 0


@pytest.mark.parametrize(
    "estado", [Estado.PREPARANDO, Estado.MANUTENCAO, Estado.AGUARDANDO_LIMPEZA]
)
def test_bloqueia_pedido_e_credito_nos_estados_incompativeis(estado, relogio):
    maquina = Maquina(credito_centavos=1000, estado=estado)
    for acao in [
        lambda: maquina.inserir_credito(50),
        lambda: maquina.pedir(CARDAPIO[1], 0, relogio()),
    ]:
        with pytest.raises(ErroNegocio):
            acao()
    assert maquina.credito_centavos == 1000


@pytest.mark.parametrize("acucar", [-1, 4, 1.5, True, "1"])
def test_acucar_invalido(acucar, relogio):
    maquina = Maquina(credito_centavos=1000)
    with pytest.raises(ErroNegocio, match="Açúcar"):
        maquina.pedir(CARDAPIO[1], acucar, relogio())
    assert maquina.credito_centavos == 1000
    assert maquina.estoque.niveis["copos"] == 50


@pytest.mark.parametrize(
    "produto_id,base,preco,segundos",
    [
        (1, (40, 8, 0, 0), 400, 5),
        (2, (120, 8, 0, 0), 450, 8),
        (3, (40, 8, 150, 0), 600, 10),
        (4, (40, 8, 100, 5), 650, 12),
        (5, (50, 0, 120, 30), 700, 12),
    ],
)
@pytest.mark.parametrize("acucar", [0, 1, 2, 3])
def test_receitas_e_acucar(produto_id, base, preco, segundos, acucar, relogio):
    maquina = Maquina(credito_centavos=1000)
    produto = CARDAPIO[produto_id]
    pedido = maquina.pedir(produto, acucar, relogio())
    assert pedido.status == StatusPedido.EM_PREPARO
    assert maquina.credito_centavos == 1000 - preco
    assert (pedido.previsao_termino - pedido.criado_em).total_seconds() == segundos
    esperado = dict(zip(["agua", "cafe", "leite", "chocolate"], base, strict=True))
    esperado.update(acucar=acucar * 5, copos=1)
    for item, consumo in esperado.items():
        assert maquina.estoque.niveis[item] == RESERVATORIOS[item].capacidade - consumo


def test_credito_insuficiente_nao_consume_estoque(relogio):
    maquina = Maquina(credito_centavos=399)
    with pytest.raises(ErroNegocio) as erro:
        maquina.pedir(CARDAPIO[1], 0, relogio())
    assert erro.value.status_http == 402
    assert maquina.estoque.niveis["agua"] == 2000


@pytest.mark.parametrize("item", list(RESERVATORIOS))
def test_estoque_exato_e_uma_unidade_insuficiente(item, relogio):
    produto = CARDAPIO[4]
    consumo = dict(agua=40, cafe=8, leite=100, chocolate=5, acucar=5, copos=1)
    maquina = Maquina(credito_centavos=1000)
    maquina.estoque.niveis[item] = consumo[item] - 1
    with pytest.raises(ErroNegocio) as erro:
        maquina.pedir(produto, 1, relogio())
    assert erro.value.status_http == 409
    assert maquina.credito_centavos == 1000
    maquina.estoque.niveis[item] = consumo[item]
    maquina.pedir(produto, 1, relogio())
    assert maquina.estoque.niveis[item] == 0


def test_fronteira_temporal_e_contagem_sem_duplicacao(relogio):
    maquina = Maquina(credito_centavos=1000)
    pedido = maquina.pedir(CARDAPIO[1], 0, relogio())
    relogio.avancar(4.999)
    assert not maquina.concluir_vencido(pedido, relogio())
    relogio.avancar(0.001)
    assert maquina.concluir_vencido(pedido, relogio())
    assert not maquina.concluir_vencido(pedido, relogio())
    assert maquina.preparos_desde_limpeza == 1
    assert pedido.concluido_em == pedido.previsao_termino


def test_cancelamento_nao_devolve_ingredientes_nem_conta_preparo(relogio):
    maquina = Maquina(credito_centavos=1000)
    pedido = maquina.pedir(CARDAPIO[4], 2, relogio())
    maquina.cancelar(pedido)
    assert maquina.credito_centavos == 1000
    assert maquina.estoque.niveis["leite"] == 900
    assert maquina.estoque.niveis["copos"] == 49
    assert maquina.preparos_desde_limpeza == 0
    with pytest.raises(ErroNegocio):
        maquina.cancelar(pedido)
    relogio.avancar(12)
    assert not maquina.concluir_vencido(pedido, relogio())


def test_trigesimo_preparo_bloqueia_ate_limpeza(relogio):
    maquina = Maquina(credito_centavos=1000, preparos_desde_limpeza=29)
    pedido = maquina.pedir(CARDAPIO[1], 0, relogio())
    relogio.avancar(5)
    maquina.concluir_vencido(pedido, relogio())
    assert maquina.estado == Estado.AGUARDANDO_LIMPEZA
    maquina.manutencao(True)
    maquina.manutencao(False)
    assert maquina.estado == Estado.AGUARDANDO_LIMPEZA
    maquina.manutencao(True)
    maquina.limpar()
    assert maquina.estado == Estado.MANUTENCAO
    maquina.manutencao(False)
    assert maquina.estado == Estado.PRONTA
    assert maquina.preparos_desde_limpeza == 0


def test_manutencao_invalida_e_limpeza_fora_do_modo():
    maquina = Maquina()
    for acao in [
        lambda: maquina.manutencao(False),
        maquina.limpar,
        lambda: maquina.reabastecer("agua", 1),
    ]:
        with pytest.raises(ErroNegocio):
            acao()
    maquina.manutencao(True)
    with pytest.raises(ErroNegocio):
        maquina.manutencao(True)


@pytest.mark.parametrize("item", list(RESERVATORIOS))
def test_reposicao_respeita_capacidade(item):
    maquina = Maquina()
    maquina.manutencao(True)
    maquina.estoque.niveis[item] -= 1
    maquina.reabastecer(item, 1)
    with pytest.raises(ErroNegocio) as erro:
        maquina.reabastecer(item, 1)
    assert erro.value.status_http == 422


@pytest.mark.parametrize(
    "item,quantidade", [("inexistente", 1), ("agua", 0), ("agua", -1), ("agua", True)]
)
def test_reposicao_invalida(item, quantidade):
    maquina = Maquina()
    maquina.manutencao(True)
    with pytest.raises(ErroNegocio):
        maquina.reabastecer(item, quantidade)
