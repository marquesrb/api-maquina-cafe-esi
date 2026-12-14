"""Executa testes e análise estática, preservando comandos, resultados e hashes."""

import argparse
import ast
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def blocos_radon(blocos):
    for bloco in blocos:
        yield bloco
        yield from blocos_radon(bloco.get("methods", []))
        yield from blocos_radon(bloco.get("closures", []))


def main(destino):
    destino = destino.resolve()
    destino.mkdir(parents=True, exist_ok=True)
    comandos = []

    def executar(nome, argumentos):
        comando = [sys.executable, "-m", *argumentos]
        inicio = datetime.now(UTC)
        processo = subprocess.run(
            comando,
            cwd=RAIZ,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONUTF8": "1"},
            check=False,
        )
        (destino / nome).write_text(processo.stdout, encoding="utf-8")
        (destino / (nome + ".stderr.txt")).write_text(processo.stderr, encoding="utf-8")
        comandos.append(
            {
                "comando": ["python", "-m", *argumentos],
                "inicio_utc": inicio.isoformat(),
                "fim_utc": datetime.now(UTC).isoformat(),
                "codigo_saida": processo.returncode,
                "stdout": nome,
                "stderr": nome + ".stderr.txt",
            }
        )
        return processo

    testes = executar(
        "pytest.txt",
        [
            "pytest",
            "--cov=maquina_cafe",
            "--cov-branch",
            "--cov-fail-under=75",
            "--cov-report=term-missing",
            f"--cov-report=json:{destino / 'coverage.json'}",
            f"--cov-report=xml:{destino / 'coverage.xml'}",
            f"--cov-report=html:{destino / 'htmlcov'}",
            f"--junitxml={destino / 'junit.xml'}",
            "-q",
        ],
    )
    ruff = executar(
        "ruff.json", ["ruff", "check", "src", "tests", "scripts", "--output-format=json"]
    )
    formato = executar("formato.txt", ["ruff", "format", "--check", "src", "tests", "scripts"])
    pylint = executar(
        "pylint.json",
        [
            "pylint",
            "--disable=all",
            "--enable=duplicate-code,too-many-branches,too-many-statements,"
            "too-many-nested-blocks,too-many-arguments,too-many-locals",
            "--min-similarity-lines=6",
            "--persistent=no",
            "--output-format=json",
            "src/maquina_cafe",
        ],
    )
    cc = executar("complexidade.json", ["radon", "cc", "src/maquina_cafe", "-j"])
    raw = executar("tamanho.json", ["radon", "raw", "src/maquina_cafe", "-j"])
    mi = executar("manutenibilidade.json", ["radon", "mi", "src/maquina_cafe", "-j"])
    hal = executar("halstead.json", ["radon", "hal", "src/maquina_cafe", "-j"])
    codigos = {
        "pytest": testes.returncode,
        "ruff": ruff.returncode,
        "formato": formato.returncode,
        "pylint": pylint.returncode,
        "radon_cc": cc.returncode,
        "radon_raw": raw.returncode,
        "radon_mi": mi.returncode,
        "radon_hal": hal.returncode,
    }
    arquivos = [
        *sorted((RAIZ / "src").rglob("*.py")),
        RAIZ / "src/maquina_cafe/schema.sql",
        *sorted((RAIZ / "tests").rglob("*.py")),
        *sorted((RAIZ / "scripts").glob("*.py")),
        RAIZ / "pyproject.toml",
        RAIZ / "requirements.lock",
    ]
    resumo = {
        "executado_em_utc": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "plataforma": platform.platform(),
        "codigos_saida": codigos,
        "versoes": {
            p: importlib.metadata.version(p)
            for p in [
                "fastapi",
                "starlette",
                "pydantic",
                "pytest",
                "pytest-cov",
                "coverage",
                "httpx2",
                "ruff",
                "radon",
                "pylint",
                "reportlab",
                "PyMuPDF",
            ]
        },
        "sha256_fontes": {
            p.relative_to(RAIZ).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in arquivos
        },
    }
    if testes.returncode == 0:
        resumo["cobertura"] = json.loads((destino / "coverage.json").read_text("utf-8"))["totals"]
        casos = ET.parse(destino / "junit.xml").getroot().findall(".//testcase")
        resumo["testes"] = len(casos)
        resumo["testes_por_tipo"] = {}
        for tipo in ["unitarios", "integracao"]:
            selecionados = [c for c in casos if f".{tipo}." in c.attrib["classname"]]
            resumo["testes_por_tipo"][tipo] = {
                "total": len(selecionados),
                "falhas": sum(c.find("failure") is not None for c in selecionados),
                "erros": sum(c.find("error") is not None for c in selecionados),
                "ignorados": sum(c.find("skipped") is not None for c in selecionados),
            }
    if cc.returncode == 0:
        blocos = [b for v in json.loads(cc.stdout).values() for b in blocos_radon(v)]
        resumo["complexidade_maxima"] = max(b["complexity"] for b in blocos)
        resumo["blocos_radon"] = len(blocos)
        resumo["complexidade_media"] = sum(b["complexity"] for b in blocos) / len(blocos)
    if raw.returncode == 0:
        dados = json.loads(raw.stdout)
        resumo["tamanho"] = {k: sum(f[k] for f in dados.values()) for k in ["loc", "lloc", "sloc"]}
    if mi.returncode == 0:
        valores = [v["mi"] for v in json.loads(mi.stdout).values()]
        resumo["mi_minimo"] = min(valores)
        resumo["mi_maximo"] = max(valores)
    if pylint.stdout.strip().startswith("["):
        achados = json.loads(pylint.stdout)
        resumo["pylint_achados"] = len(achados)
        resumo["duplicacoes_R0801"] = sum(a["symbol"] == "duplicate-code" for a in achados)
    inventario = []
    for caminho in sorted((RAIZ / "src").rglob("*.py")):
        arvore = ast.parse(caminho.read_text("utf-8"))
        inventario.append(
            {
                "arquivo": caminho.relative_to(RAIZ).as_posix(),
                "classes": [n.name for n in ast.walk(arvore) if isinstance(n, ast.ClassDef)],
                "funcoes": [n.name for n in ast.walk(arvore) if isinstance(n, ast.FunctionDef)],
                "imports_internos": sorted(
                    {
                        n.module
                        for n in ast.walk(arvore)
                        if isinstance(n, ast.ImportFrom)
                        and (n.module or "").startswith("maquina_cafe")
                    }
                ),
            }
        )
    for nome, dados in [
        ("resumo.json", resumo),
        ("comandos.json", comandos),
        ("inventario.json", inventario),
    ]:
        (destino / nome).write_text(json.dumps(dados, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(resumo, indent=2, ensure_ascii=False))
    return int(any(codigos.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=RAIZ / "docs/evidencias/final")
    raise SystemExit(main(parser.parse_args().saida))
