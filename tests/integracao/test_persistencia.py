import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from maquina_cafe.dominio import ErroNegocio, Estado
from maquina_cafe.main import criar_app
from maquina_cafe.persistencia import SessaoSQLite


def test_reinicio_preserva_estoque_credito_pedido_preco_e_contador(config, relogio):
    with TestClient(criar_app(config, relogio)) as api:
        token = api.post(
            "/operador/login", json={"usuario": config.usuario, "senha": config.senha}
        ).json()["token"]
        headers = {"Authorization": "Bearer " + token}
        api.put("/operador/produtos/1/preco", json={"preco": 4.25}, headers=headers)
        api.post("/credito", json={"valor": 10})
        pedido_id = api.post("/pedidos", json={"produtoId": 4, "acucar": 2}).json()["id"]
    with TestClient(criar_app(config, relogio)) as api:
        assert api.get("/status").json() == {
            "estado": "PREPARANDO",
            "credito": 3.5,
            "preparosDesdeLimpeza": 0,
        }
        assert api.get("/produtos").json()[0]["preco"] == 4.25
        assert api.get("/operador/estoque", headers=headers).status_code == 401
        relogio.avancar(12)
        assert api.get(f"/pedidos/{pedido_id}").json()["status"] == "CONCLUIDO"
    with TestClient(criar_app(config, relogio)) as api:
        assert api.get("/status").json()["preparosDesdeLimpeza"] == 1
        token = api.post(
            "/operador/login", json={"usuario": config.usuario, "senha": config.senha}
        ).json()["token"]
        estoque = api.get("/operador/estoque", headers={"Authorization": "Bearer " + token}).json()
        assert estoque["reservatorios"][0]["atual"] == 1960
        assert estoque["reservatorios"][-1]["atual"] == 49


def test_manutencao_persiste_entre_instancias(servico, repositorio, relogio):
    from maquina_cafe.servico import ServicoMaquina

    servico.manutencao(True)
    repositorio.inicializar()
    assert ServicoMaquina(repositorio, relogio).status().estado == Estado.MANUTENCAO


def test_falha_de_gravacao_reverte_pedido_credito_e_consumo(api, servico, monkeypatch):
    api.post("/credito", json={"valor": 10})

    def falhar(self, maquina):
        raise sqlite3.OperationalError("falha simulada de gravação")

    with monkeypatch.context() as alteracoes:
        alteracoes.setattr(SessaoSQLite, "salvar_maquina", falhar)
        resposta = api.post("/pedidos", json={"produtoId": 4, "acucar": 2})
        assert resposta.status_code == 503
        assert resposta.json()["erro"] == "BANCO_INDISPONIVEL"
    maquina = servico.status()
    assert maquina.credito_centavos == 1000
    assert maquina.estoque.niveis["agua"] == 2000
    assert maquina.estoque.niveis["copos"] == 50
    with servico.repositorio.transacao() as sessao:
        assert sessao.pedido_em_preparo() is None


def test_pedidos_concorrentes_cobram_uma_unica_vez(servico):
    servico.inserir_credito(1000)
    barreira = Barrier(2)

    def comprar():
        barreira.wait(timeout=5)
        try:
            servico.criar_pedido(1, 0)
            return 201
        except ErroNegocio as erro:
            return erro.status_http

    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = list(executor.map(lambda _: comprar(), range(2)))
    assert sorted(resultados) == [201, 409]
    maquina = servico.status()
    assert maquina.credito_centavos == 600
    assert maquina.estoque.niveis["copos"] == 49


def test_creditos_concorrentes_nao_perdem_atualizacoes(servico):
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(lambda _: servico.inserir_credito(50), range(20)))
    assert servico.status().credito_centavos == 1000


@pytest.mark.parametrize("preco", [0, -1, True, 10**18])
def test_servico_rejeita_preco_invalido(servico, preco):
    with pytest.raises(ErroNegocio):
        servico.alterar_preco(1, preco)
