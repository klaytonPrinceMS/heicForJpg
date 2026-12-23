"""Fixtures globais para os testes do heicForJpg."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Garantir que a raiz do projeto esteja no path de importação para
# importar o módulo principal (main.py) facilmente em testes.
RAIZ_PROJETO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))


# Fixture comum para imports do main
@pytest.fixture
def raiz_projeto() -> Path:
    return RAIZ_PROJETO
