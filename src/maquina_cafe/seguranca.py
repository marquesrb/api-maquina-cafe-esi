"""Sessões locais com tokens aleatórios e prazo de validade de uma hora."""

import hashlib
import secrets
from collections.abc import Callable
from datetime import datetime, timedelta
from threading import Lock

from maquina_cafe.config import Configuracao
from maquina_cafe.dominio import ErroNegocio
from maquina_cafe.servico import agora_utc


class Autenticacao:
    def __init__(self, config: Configuracao, relogio: Callable[[], datetime] = agora_utc):
        self.config = config
        self.relogio = relogio
        self.sessoes: dict[str, datetime] = {}
        self.trava = Lock()

    def login(self, usuario: str, senha: str) -> str:
        usuario_valido = secrets.compare_digest(usuario.encode(), self.config.usuario.encode())
        senha_valida = secrets.compare_digest(senha.encode(), self.config.senha.encode())
        if not (usuario_valido and senha_valida):
            raise ErroNegocio("NAO_AUTORIZADO", "Credenciais inválidas.", 401)
        token = secrets.token_urlsafe(32)
        agora = self.relogio()
        with self.trava:
            self.sessoes = {t: fim for t, fim in self.sessoes.items() if fim > agora}
            self.sessoes[self._resumo(token)] = agora + timedelta(hours=1)
        return token

    def validar(self, token: str) -> None:
        with self.trava:
            expiracao = self.sessoes.get(self._resumo(token))
        if expiracao is None or self.relogio() >= expiracao:
            raise ErroNegocio("NAO_AUTORIZADO", "Token ausente, inválido ou expirado.", 401)

    @staticmethod
    def _resumo(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()
