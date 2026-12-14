"""Entrada de compatibilidade para a auditoria reproduzível de qualidade."""

import argparse
from pathlib import Path

from auditar_qualidade import RAIZ, main

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=RAIZ / "docs/evidencias/final")
    raise SystemExit(main(parser.parse_args().saida))
