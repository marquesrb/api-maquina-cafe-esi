"""Configuração local obtida de variáveis de ambiente ou arquivo .env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Configuracao:
    banco: Path
    usuario: str
    senha: str

    @classmethod
    def do_ambiente(cls) -> Configuracao:
        load_dotenv()
        usuario = os.getenv("OPERADOR_USUARIO", "")
        senha = os.getenv("OPERADOR_SENHA", "")
        if not usuario or not senha:
            raise RuntimeError("Defina OPERADOR_USUARIO e OPERADOR_SENHA; consulte .env.example.")
        return cls(Path(os.getenv("BANCO_CAMINHO", "data/maquina.db")), usuario, senha)
