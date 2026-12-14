from datetime import timedelta

import pytest


def test_fluxo_completo_do_enunciado(api, autorizacao, relogio):
    cardapio = api.get("/produtos").json()
    assert [p["preco"] for p in cardapio] == [4, 4.5, 6, 6.5, 7]
    assert [p["tempoPreparo"] for p in cardapio] == [5, 8, 10, 12, 12]
    assert all(p["disponivel"] for p in cardapio)
    assert api.post("/credito", json={"valor": 10}).json() == {"credito": 10}
    resposta = api.post("/pedidos", json={"produtoId": 4, "acucar": 2})
    assert resposta.status_code == 201
    pedido = resposta.json()
    assert pedido["creditoRestante"] == 3.5
    assert pedido["status"] == "EM_PREPARO"
    assert api.post("/pedidos", json={"produtoId": 1}).status_code == 409
    assert api.get("/status").json()["estado"] == "PREPARANDO"
    relogio.avancar(12)
    assert api.get(f"/pedidos/{pedido['id']}").json()["status"] == "CONCLUIDO"
    assert api.get("/status").json()["preparosDesdeLimpeza"] == 1
    assert api.post("/pedidos", json={"produtoId": 5}).status_code == 402
    assert api.post("/troco").json() == {"valorDevolvido": 3.5, "credito": 0}
    assert api.get("/operador/estoque").status_code == 401
    estoque = api.get("/operador/estoque", headers=autorizacao).json()["reservatorios"]
    assert {r["item"]: r["atual"] for r in estoque} == {
        "agua": 1960,
        "cafe": 492,
        "leite": 900,
        "chocolate": 395,
        "acucar": 290,
        "copos": 49,
    }


@pytest.mark.parametrize("valor", [-1, 0, 0.25, 3, 0.501, "1", True, None, {"x": 1}])
def test_valores_de_credito_invalidos(api, valor):
    resposta = api.post("/credito", json={"valor": valor})
    assert resposta.status_code == 400
    assert set(resposta.json()) == {"erro", "mensagem"}
    assert api.get("/status").json()["credito"] == 0


@pytest.mark.parametrize("acucar", [-1, 4, 1.5, "2", True, None])
def test_acucar_invalido_na_api(api, acucar):
    api.post("/credito", json={"valor": 10})
    resposta = api.post("/pedidos", json={"produtoId": 1, "acucar": acucar})
    assert resposta.status_code == 400
    assert api.get("/status").json()["credito"] == 10


@pytest.mark.parametrize("rota", ["/pedidos/999", "/pedidos/abc", "/inexistente"])
def test_erros_de_recurso_padronizados(api, rota):
    resposta = api.get(rota)
    assert resposta.status_code in (400, 404)
    assert set(resposta.json()) == {"erro", "mensagem"}


def test_produto_e_pedido_inexistentes(api, autorizacao):
    assert api.post("/pedidos", json={"produtoId": 999}).status_code == 404
    assert api.post("/pedidos/999/cancelar").status_code == 404
    resposta = api.put("/operador/produtos/999/preco", json={"preco": 5}, headers=autorizacao)
    assert resposta.status_code == 404


def test_cancelamento_repetido_e_no_instante_de_conclusao(api, relogio):
    api.post("/credito", json={"valor": 10})
    primeiro = api.post("/pedidos", json={"produtoId": 1}).json()["id"]
    assert api.post(f"/pedidos/{primeiro}/cancelar").json()["creditoRestante"] == 10
    assert api.post(f"/pedidos/{primeiro}/cancelar").status_code == 409
    segundo = api.post("/pedidos", json={"produtoId": 1}).json()["id"]
    relogio.avancar(5)
    assert api.post(f"/pedidos/{segundo}/cancelar").status_code == 409
    assert api.get(f"/pedidos/{segundo}").json()["status"] == "CONCLUIDO"
    assert api.get("/status").json()["credito"] == 6


@pytest.mark.parametrize(
    "metodo,rota,corpo",
    [
        ("get", "/operador/estoque", None),
        ("post", "/operador/estoque/reabastecer", {"item": "agua", "quantidade": 1}),
        ("put", "/operador/produtos/1/preco", {"preco": 5}),
        ("post", "/operador/manutencao", {"ativa": True}),
        ("post", "/operador/limpeza", None),
        ("get", "/operador/relatorio?inicio=2026-12-01T00:00:00Z&fim=2027-01-01T00:00:00Z", None),
    ],
)
def test_todas_as_operacoes_de_operador_exigem_token(api, metodo, rota, corpo):
    resposta = api.request(metodo, rota, json=corpo)
    assert resposta.status_code == 401
    assert resposta.headers["www-authenticate"] == "Bearer"


def test_login_invalido_token_invalido_e_expirado(api, autorizacao, relogio):
    assert api.post("/operador/login", json={"usuario": "x", "senha": "x"}).status_code == 401
    assert (
        api.get("/operador/estoque", headers={"Authorization": "Bearer invalido"}).status_code
        == 401
    )
    relogio.avancar(3600)
    assert api.get("/operador/estoque", headers=autorizacao).status_code == 401
    novo = api.post(
        "/operador/login", json={"usuario": "operador", "senha": "senha-de-teste"}
    ).json()
    assert (
        api.get(
            "/operador/estoque", headers={"Authorization": "Bearer " + novo["token"]}
        ).status_code
        == 200
    )


def test_reabastecimento_manutencao_e_alerta_exato(api, autorizacao, servico):
    assert (
        api.post(
            "/operador/estoque/reabastecer",
            headers=autorizacao,
            json={"item": "agua", "quantidade": 1},
        ).status_code
        == 409
    )
    # Estado de estoque controlado para exercitar precisamente a fronteira 399/400 ml.
    with servico.repositorio.transacao() as sessao:
        maquina = sessao.maquina()
        maquina.estoque.niveis["agua"] = 399
        sessao.salvar_maquina(maquina)
    reservatorios = api.get("/operador/estoque", headers=autorizacao).json()["reservatorios"]
    assert reservatorios[0]["nivelBaixo"] is True
    api.post("/operador/manutencao", json={"ativa": True}, headers=autorizacao)
    resposta = api.post(
        "/operador/estoque/reabastecer", headers=autorizacao, json={"item": "agua", "quantidade": 1}
    )
    assert resposta.json()["reservatorios"][0]["nivelBaixo"] is False
    assert (
        api.post(
            "/operador/estoque/reabastecer",
            headers=autorizacao,
            json={"item": "agua", "quantidade": 1601},
        ).status_code
        == 422
    )
    assert api.post("/pedidos", json={"produtoId": 1}).status_code == 503
    assert api.post("/credito", json={"valor": 1}).status_code == 503
    assert api.post("/troco").status_code == 200
    assert api.post("/operador/limpeza", headers=autorizacao).status_code == 200
    assert (
        api.post("/operador/manutencao", json={"ativa": False}, headers=autorizacao).status_code
        == 200
    )


def test_disponibilidade_considera_copo_mas_nao_acucar(api, servico):
    with servico.repositorio.transacao() as sessao:
        maquina = sessao.maquina()
        maquina.estoque.niveis["acucar"] = 0
        sessao.salvar_maquina(maquina)
    assert all(p["disponivel"] for p in api.get("/produtos").json())
    api.post("/credito", json={"valor": 10})
    assert api.post("/pedidos", json={"produtoId": 1, "acucar": 1}).status_code == 409
    with servico.repositorio.transacao() as sessao:
        maquina = sessao.maquina()
        maquina.estoque.niveis["copos"] = 0
        sessao.salvar_maquina(maquina)
    assert all(not p["disponivel"] for p in api.get("/produtos").json())


@pytest.mark.parametrize("preco", [0, -1, 0.001, True, "5"])
def test_preco_invalido(api, autorizacao, preco):
    assert (
        api.put(
            "/operador/produtos/1/preco", headers=autorizacao, json={"preco": preco}
        ).status_code
        == 400
    )


def test_relatorio_periodo_precos_historicos_e_cancelamento(api, autorizacao, relogio):
    inicio = relogio()
    api.post("/credito", json={"valor": 20})
    api.post("/pedidos", json={"produtoId": 1})
    api.put("/operador/produtos/1/preco", json={"preco": 6}, headers=autorizacao)
    periodo = {"inicio": inicio.isoformat(), "fim": (inicio + timedelta(days=1)).isoformat()}
    assert (
        api.get("/operador/relatorio", params=periodo, headers=autorizacao).json()["quantidade"]
        == 0
    )
    relogio.avancar(5)
    api.post("/pedidos", json={"produtoId": 1})
    relogio.avancar(5)
    terceiro = api.post("/pedidos", json={"produtoId": 5}).json()["id"]
    api.post(f"/pedidos/{terceiro}/cancelar")
    dados = api.get("/operador/relatorio", params=periodo, headers=autorizacao).json()
    assert (dados["quantidade"], dados["faturamento"]) == (2, 10)
    assert dados["porBebida"][0]["faturamento"] == 10
    # A conclusão exatamente no fim fica fora; exatamente no início fica dentro.
    periodo = {
        "inicio": (inicio + timedelta(seconds=5)).isoformat(),
        "fim": (inicio + timedelta(seconds=10)).isoformat(),
    }
    dados = api.get("/operador/relatorio", params=periodo, headers=autorizacao).json()
    assert (dados["quantidade"], dados["faturamento"]) == (1, 4)


@pytest.mark.parametrize(
    "inicio,fim",
    [
        ("2026-12-07", "2026-12-08"),
        ("2026-12-08T00:00:00Z", "2026-12-07T00:00:00Z"),
        ("2026-12-07T00:00:00Z", "2026-12-07T00:00:00Z"),
        ("invalido", "invalido"),
    ],
)
def test_periodo_invalido(api, autorizacao, inicio, fim):
    assert (
        api.get(
            "/operador/relatorio", headers=autorizacao, params={"inicio": inicio, "fim": fim}
        ).status_code
        == 400
    )


def test_trinta_preparos_e_limpeza_pela_api(api, autorizacao, relogio):
    for numero in range(30):
        if numero % 5 == 0:
            assert api.post("/credito", json={"valor": 20}).status_code == 200
        assert api.post("/pedidos", json={"produtoId": 1}).status_code == 201
        relogio.avancar(5)
    assert api.get("/status").json()["estado"] == "AGUARDANDO_LIMPEZA"
    assert api.post("/pedidos", json={"produtoId": 1}).status_code == 503
    api.post("/operador/manutencao", json={"ativa": True}, headers=autorizacao)
    api.post("/operador/manutencao", json={"ativa": False}, headers=autorizacao)
    assert api.get("/status").json()["estado"] == "AGUARDANDO_LIMPEZA"
    api.post("/operador/manutencao", json={"ativa": True}, headers=autorizacao)
    api.post("/operador/limpeza", headers=autorizacao)
    api.post("/operador/manutencao", json={"ativa": False}, headers=autorizacao)
    status = api.get("/status").json()
    assert (status["estado"], status["preparosDesdeLimpeza"]) == ("PRONTA", 0)


def test_swagger_e_contratos_disponiveis(api):
    assert api.get("/docs").status_code == 200
    contratos = api.get("/openapi.json").json()
    assert len(contratos["paths"]) == 14
    assert "HTTPBearer" in contratos["components"]["securitySchemes"]


def test_nao_entra_em_manutencao_durante_preparo(api, autorizacao):
    api.post("/credito", json={"valor": 10})
    api.post("/pedidos", json={"produtoId": 1})
    resposta = api.post("/operador/manutencao", json={"ativa": True}, headers=autorizacao)
    assert resposta.status_code == 409
    assert api.get("/status").json()["estado"] == "PREPARANDO"


def test_corpo_json_malformado_e_campo_extra(api):
    assert (
        api.post("/credito", content="{", headers={"Content-Type": "application/json"}).status_code
        == 400
    )
    assert api.post("/credito", json={"valor": 1, "extra": True}).status_code == 400
