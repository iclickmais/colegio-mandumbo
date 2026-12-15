"""Autenticação simples do painel administrativo.

A palavra-passe nunca é guardada no browser: depois do login é emitido um
token assinado (HMAC-SHA256) com validade limitada.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time

from .config import ADMIN_PASSWORD, ADMIN_USER, SECRET_KEY, TOKEN_TTL_HOURS


def _assinar(payload: bytes) -> str:
    return hmac.new(SECRET_KEY.encode(), payload, hashlib.sha256).hexdigest()


def criar_token() -> tuple[str, int]:
    expira_em = int(time.time()) + TOKEN_TTL_HOURS * 3600
    corpo = {"exp": expira_em, "nonce": secrets.token_hex(8)}
    cru = json.dumps(corpo, separators=(",", ":")).encode()
    token = base64.urlsafe_b64encode(cru).decode().rstrip("=") + "." + _assinar(cru)
    return token, expira_em


def token_valido(token: str) -> bool:
    try:
        codificado, assinatura = token.split(".", 1)
        cru = base64.urlsafe_b64decode(codificado + "=" * (-len(codificado) % 4))
        if not hmac.compare_digest(assinatura, _assinar(cru)):
            return False
        corpo = json.loads(cru)
        return int(corpo["exp"]) > time.time()
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return False


def palavra_passe_valida(palavra_passe: str) -> bool:
    if not ADMIN_PASSWORD:
        return False
    return hmac.compare_digest(palavra_passe.encode(), ADMIN_PASSWORD.encode())


def credenciais_validas(utilizador: str | None, palavra_passe: str) -> bool:
    if not palavra_passe_valida(palavra_passe):
        return False
    if ADMIN_USER:
        return hmac.compare_digest((utilizador or "").encode(), ADMIN_USER.encode())
    return True
