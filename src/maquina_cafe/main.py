"""Composição da aplicação e tratamento uniforme de erros HTTP."""

import sqlite3
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from maquina_cafe.api import ErroSaida, registrar_rotas
from maquina_cafe.config import Configuracao
from maquina_cafe.dominio import ErroNegocio
from maquina_cafe.persistencia import RepositorioSQLite
from maquina_cafe.seguranca import Autenticacao
from maquina_cafe.servico import ServicoMaquina, agora_utc


def criar_app(
    config: Configuracao | None = None, relogio: Callable[[], datetime] = agora_utc
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        configuracao = config or Configuracao.do_ambiente()
        repositorio = RepositorioSQLite(configuracao.banco)
        repositorio.inicializar()
        app.state.servico = ServicoMaquina(repositorio, relogio)
        app.state.autenticacao = Autenticacao(configuracao, relogio)
        yield

    respostas = {
        c: {"model": ErroSaida, "description": d}
        for c, d in {
            400: "Entrada inválida",
            401: "Autenticação necessária",
            402: "Crédito insuficiente",
            404: "Recurso inexistente",
            409: "Conflito com estado ou estoque",
            422: "Capacidade excedida",
            503: "Máquina bloqueada ou banco indisponível",
        }.items()
    }
    app = FastAPI(
        title="Máquina de café — ESI",
        version="1.0.0",
        lifespan=lifespan,
        description="Máquina única, com crédito compartilhado no painel físico. "
        "Valores monetários em reais. Datas ISO 8601 com fuso. "
        "Cardápio considera receita sem açúcar e um copo. "
        "Relatórios incluem somente conclusões no intervalo [início, fim). "
        "Autentique em /operador/login e use o token em Authorize.",
        responses=respostas,
    )

    @app.exception_handler(ErroNegocio)
    async def erro_negocio(request: Request, erro: ErroNegocio):
        cabecalhos = {"WWW-Authenticate": "Bearer"} if erro.status_http == 401 else None
        return JSONResponse(
            status_code=erro.status_http,
            content={"erro": erro.codigo, "mensagem": erro.mensagem},
            headers=cabecalhos,
        )

    @app.exception_handler(RequestValidationError)
    async def entrada_invalida(request: Request, erro: RequestValidationError):
        campos = [".".join(str(p) for p in e["loc"]) for e in erro.errors()]
        return JSONResponse(
            status_code=400,
            content={
                "erro": "DADOS_INVALIDOS",
                "mensagem": "Verifique os dados: " + ", ".join(campos),
            },
        )

    @app.exception_handler(HTTPException)
    async def erro_http(request: Request, erro: HTTPException):
        return JSONResponse(
            status_code=erro.status_code,
            content={"erro": "ERRO_HTTP", "mensagem": str(erro.detail)},
            headers=erro.headers,
        )

    @app.exception_handler(sqlite3.OperationalError)
    async def banco_indisponivel(request: Request, erro: sqlite3.OperationalError):
        return JSONResponse(
            status_code=503,
            content={
                "erro": "BANCO_INDISPONIVEL",
                "mensagem": "Banco indisponível; tente novamente.",
            },
        )

    registrar_rotas(app)
    return app


app = criar_app()
