from pathlib import Path

import pytest

from maquina_cafe.config import Configuracao
from maquina_cafe.servico import agora_utc


def test_configuracao_lida_do_ambiente(monkeypatch):
    monkeypatch.setenv("OPERADOR_USUARIO", "aluna")
    monkeypatch.setenv("OPERADOR_SENHA", "senha-configurada")
    monkeypatch.setenv("BANCO_CAMINHO", "data/teste.db")
    assert Configuracao.do_ambiente() == Configuracao(
        Path("data/teste.db"), "aluna", "senha-configurada"
    )


def test_configuracao_exige_credenciais(monkeypatch):
    monkeypatch.setenv("OPERADOR_USUARIO", "")
    monkeypatch.setenv("OPERADOR_SENHA", "")
    with pytest.raises(RuntimeError, match="OPERADOR_USUARIO"):
        Configuracao.do_ambiente()


def test_relogio_real_tem_fuso():
    assert agora_utc().utcoffset().total_seconds() == 0
