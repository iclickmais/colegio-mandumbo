#!/usr/bin/env python3
"""Descarrega um backup completo do site publicado (matrículas, mensagens e documentos).

Uso:
    cd colegio-mandumbo
    set -a; . ./.env; set +a
    python3 scripts/backup_blob.py [pasta-destino]

Variáveis: SITE_URL (por omissão https://colegiomandumbo.vercel.app),
ADMIN_USER e ADMIN_PASSWORD.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = os.getenv("SITE_URL", "https://colegiomandumbo.vercel.app").rstrip("/")
UTILIZADOR = os.getenv("ADMIN_USER", "")
PALAVRA_PASSE = os.getenv("ADMIN_PASSWORD", "")


def pedido(caminho: str, dados: dict | None = None, token: str | None = None):
    cabecalhos = {"Content-Type": "application/json"}
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"
    return urllib.request.urlopen(
        urllib.request.Request(
            BASE + caminho,
            data=json.dumps(dados).encode() if dados is not None else None,
            headers=cabecalhos,
            method="POST" if dados is not None else "GET",
        ),
        timeout=180,
    )


def main() -> None:
    if not UTILIZADOR or not PALAVRA_PASSE:
        sys.exit("Defina ADMIN_USER e ADMIN_PASSWORD (ex.: set -a; . ./.env; set +a).")
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "backups")
    destino.mkdir(parents=True, exist_ok=True)

    with pedido("/api/admin/login", {"user": UTILIZADOR, "password": PALAVRA_PASSE}) as resposta:
        token = json.load(resposta)["token"]

    with pedido("/api/admin/backup.zip", token=token) as resposta:
        conteudo = resposta.read()

    ficheiro = destino / f"backup-mandumbo-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"
    ficheiro.write_bytes(conteudo)
    print(f"Backup guardado em {ficheiro} ({len(conteudo)} bytes)")


if __name__ == "__main__":
    main()
