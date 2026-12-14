"""Demonstra o cenário do professor por HTTP real; exige máquina recém-iniciada."""

import argparse
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from dotenv import load_dotenv


def demonstrar(base: str, destino: Path) -> None:
    load_dotenv()
    evidencias = []

    def chamar(metodo, rota, corpo=None, esperado=200, token=None, registrar=True):
        cabecalhos = {"Content-Type": "application/json"}
        if token:
            cabecalhos["Authorization"] = "Bearer " + token
        requisicao = Request(
            base + rota,
            method=metodo,
            headers=cabecalhos,
            data=json.dumps(corpo).encode() if corpo is not None else None,
        )
        try:
            resposta = urlopen(requisicao, timeout=20)
        except HTTPError as erro:
            resposta = erro
        with resposta:
            status = resposta.code
            dados = json.loads(resposta.read())
        assert status == esperado, f"{metodo} {rota}: esperado {esperado}; obtido {status}: {dados}"
        if registrar:
            evidencias.append(
                {
                    "metodo": metodo,
                    "rota": rota,
                    "entrada": corpo,
                    "status_esperado": esperado,
                    "status_obtido": status,
                    "resposta": dados,
                }
            )
        print(f"{metodo} {rota}: {status}")
        return dados

    inicial = chamar("GET", "/status")
    assert inicial == {"estado": "PRONTA", "credito": 0, "preparosDesdeLimpeza": 0}, (
        "Use um banco novo, sem substituir um banco com dados que deseja preservar."
    )
    chamar("GET", "/produtos")
    chamar("POST", "/credito", {"valor": 10})
    pedido = chamar("POST", "/pedidos", {"produtoId": 4, "acucar": 2}, 201)
    assert pedido["creditoRestante"] == 3.5
    chamar("POST", "/pedidos", {"produtoId": 1, "acucar": 0}, 409)
    time.sleep(12.1)
    concluido = chamar("GET", f"/pedidos/{pedido['id']}")
    assert concluido["status"] == "CONCLUIDO"
    chamar("POST", "/pedidos", {"produtoId": 5, "acucar": 0}, 402)
    assert chamar("POST", "/troco")["valorDevolvido"] == 3.5
    chamar("GET", "/operador/estoque", esperado=401)
    credenciais = {"usuario": os.environ["OPERADOR_USUARIO"], "senha": os.environ["OPERADOR_SENHA"]}
    token = chamar("POST", "/operador/login", credenciais, registrar=False)["token"]
    estoque = chamar("GET", "/operador/estoque", token=token)
    assert {r["item"]: r["atual"] for r in estoque["reservatorios"]} == {
        "agua": 1960,
        "cafe": 492,
        "leite": 900,
        "chocolate": 395,
        "acucar": 290,
        "copos": 49,
    }
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(
            {
                "executado_em_utc": datetime.now(UTC).isoformat(),
                "base": base,
                "chamadas": evidencias,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"Fluxo conferido. Evidência: {destino}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--saida", type=Path, default=Path("docs/evidencias/http/demonstracao_http.json")
    )
    argumentos = parser.parse_args()
    demonstrar(argumentos.url.rstrip("/"), argumentos.saida)
