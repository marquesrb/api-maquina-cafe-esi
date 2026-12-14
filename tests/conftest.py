from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from maquina_cafe.config import Configuracao
from maquina_cafe.main import criar_app
from maquina_cafe.persistencia import RepositorioSQLite
from maquina_cafe.servico import ServicoMaquina


class RelogioControlado:
    def __init__(self):
        self.instante = datetime(2026, 12, 7, 12, tzinfo=UTC)

    def __call__(self):
        return self.instante

    def avancar(self, segundos):
        self.instante += timedelta(seconds=segundos)


@pytest.fixture
def relogio():
    return RelogioControlado()


@pytest.fixture
def config(tmp_path):
    return Configuracao(tmp_path / "maquina.db", "operador", "senha-de-teste")


@pytest.fixture
def api(config, relogio):
    with TestClient(criar_app(config, relogio)) as cliente:
        yield cliente


@pytest.fixture
def autorizacao(api):
    resposta = api.post("/operador/login", json={"usuario": "operador", "senha": "senha-de-teste"})
    assert resposta.status_code == 200
    return {"Authorization": "Bearer " + resposta.json()["token"]}


@pytest.fixture
def repositorio(config):
    repositorio = RepositorioSQLite(config.banco)
    repositorio.inicializar()
    return repositorio


@pytest.fixture
def servico(repositorio, relogio):
    return ServicoMaquina(repositorio, relogio)
