"""Inicia servidor temporário e demonstra o fluxo sem alterar o banco de uso normal."""

import argparse
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parents[1]


def main(destino):
    destino.mkdir(parents=True, exist_ok=True)
    with socket.socket() as reserva:
        reserva.bind(("127.0.0.1", 0))
        porta = reserva.getsockname()[1]
    base = f"http://127.0.0.1:{porta}"
    with tempfile.TemporaryDirectory(prefix="esi-http-") as temporario:
        ambiente = os.environ.copy()
        ambiente.update(
            OPERADOR_USUARIO="demonstracao",
            OPERADOR_SENHA="senha-local-demo",
            BANCO_CAMINHO=str(Path(temporario) / "demo.db"),
        )
        ambiente["PYTHONUTF8"] = "1"
        with (destino / "servidor_http.txt").open("w", encoding="utf-8") as log:
            processo = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "maquina_cafe.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(porta),
                ],
                cwd=RAIZ,
                env=ambiente,
                stdout=log,
                stderr=log,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            try:
                for _ in range(100):
                    if processo.poll() is not None:
                        raise RuntimeError(
                            "O servidor terminou antes da demonstração; consulte o log."
                        )
                    try:
                        with urlopen(base + "/status", timeout=1):
                            break
                    except URLError:
                        time.sleep(0.1)
                else:
                    raise TimeoutError("O servidor não iniciou em tempo hábil.")
                # Somente o subprocesso de demonstração recebe estas credenciais temporárias.
                resultado = subprocess.run(
                    [
                        sys.executable,
                        "scripts/demonstrar.py",
                        "--url",
                        base,
                        "--saida",
                        str(destino / "demonstracao_http.json"),
                    ],
                    cwd=RAIZ,
                    env=ambiente,
                    check=False,
                )
                if resultado.returncode:
                    raise RuntimeError("A demonstração falhou.")
            finally:
                processo.terminate()
                processo.wait(timeout=10)
    print("Servidor HTTP real e banco temporário encerrados.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=RAIZ / "docs/evidencias/http")
    main(parser.parse_args().saida.resolve())
