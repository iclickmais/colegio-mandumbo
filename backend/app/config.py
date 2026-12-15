"""Configuração central do site do Colégio Mandumbo.

Todos os valores podem ser definidos por variáveis de ambiente (ver
`.env.example`). Nada de dados sensíveis fica escrito no código.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
FRONTEND_DIR = Path(os.getenv("FRONTEND_DIR", BASE_DIR / "frontend"))
BLOB_READ_WRITE_TOKEN = os.getenv("BLOB_READ_WRITE_TOKEN", "")
BLOB_STORE_ID = os.getenv("BLOB_STORE_ID", "")
VERCEL_OIDC_TOKEN = os.getenv("VERCEL_OIDC_TOKEN", "")

ADMIN_USER = os.getenv("ADMIN_USER", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
PALAVRA_PASSE_PADRAO = not ADMIN_PASSWORD

SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
SECRET_KEY_GERADA = "SECRET_KEY" not in os.environ

TOKEN_TTL_HOURS = int(os.getenv("TOKEN_TTL_HOURS", "8"))
ANO_LETIVO = os.getenv("ANO_LETIVO", "2026/2027")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()
IS_PRODUCTION = ENVIRONMENT == "production"

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))
ALLOWED_UPLOAD_EXTENSIONS = {"pdf", "jpg", "jpeg", "png", "webp"}
ALLOWED_UPLOAD_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}

CORS_ORIGINS = [
    origem.strip()
    for origem in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:8765,"
        "http://localhost:8765,https://colegiomandumbo.vercel.app",
    ).split(",")
    if origem.strip()
]
