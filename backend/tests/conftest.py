"""Configuração dos testes: armazenamento e ficheiros temporários."""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix="mandumbo-testes-")
os.environ["DATA_DIR"] = _TMP
os.environ["ADMIN_USER"] = "secretaria-teste"
os.environ["ADMIN_PASSWORD"] = "segredo-de-teste"
os.environ["SECRET_KEY"] = "chave-de-teste-apenas-para-a-suite"
os.environ["FRONTEND_DIR"] = str(Path(__file__).resolve().parents[2] / "frontend")

from fastapi.testclient import TestClient  # noqa: E402

from app.config import DATA_DIR  # noqa: E402
from app.limites import limite_formularios, limite_login  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def ambiente_limpo():
    limite_formularios.limpar()
    limite_login.limpar()
    shutil.rmtree(Path(DATA_DIR) / "armazenamento", ignore_errors=True)
    yield


@pytest.fixture
def dados_matricula() -> dict:
    return {
        "aluno_nome": "Ana Maria Fernandes",
        "data_nascimento": "2012-05-10",
        "genero": "Feminino",
        "nacionalidade": "Angolana",
        "classe": "7.ª classe",
        "turno": "Manhã",
        "escola_anterior": "Escola Primária do Samba",
        "encarregado_nome": "Manuel Fernandes",
        "parentesco": "Pai",
        "telefone": "+244 923 456 789",
        "email": "manuel.fernandes@exemplo.ao",
        "endereco": "Rua da Escola, n.º 12, Samba",
        "municipio": "Luanda",
        "observacoes": "",
        "consentimento": "true",
    }


@pytest.fixture
def token_admin(cliente) -> str:
    resposta = cliente.post("/api/admin/login", json={"user": "secretaria-teste", "password": "segredo-de-teste"})
    assert resposta.status_code == 200
    return resposta.json()["token"]
