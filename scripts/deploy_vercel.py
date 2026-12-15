#!/usr/bin/env python3
"""Publica o Colégio Mandumbo na Vercel através da API (sem CLI).

Monta o pacote de deployment:
  public/  -> frontend (servido pela CDN)
  app/     -> backend FastAPI
  main.py  -> entrypoint
  pyproject.toml, requirements.txt, vercel.json

Uso:
    cd colegio-mandumbo
    set -a; . ./.env; set +a
    python3 scripts/deploy_vercel.py
"""
from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
API = "https://api.vercel.com"


def pedir(caminho: str, dados: dict | None = None) -> dict:
    token = os.environ["VERCEL_TOKEN"]
    pedido = urllib.request.Request(
        API + caminho,
        data=json.dumps(dados).encode() if dados is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST" if dados is not None else "GET",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=180) as resposta:
            return json.load(resposta)
    except urllib.error.HTTPError as erro:
        corpo = erro.read().decode(errors="replace")
        print(f"Erro {erro.code} da Vercel: {corpo}", file=sys.stderr)
        raise


def ficheiros() -> dict[str, bytes]:
    itens: dict[str, bytes] = {}

    def juntar(origem: Path, destino: str, ignorar=()) -> None:
        for caminho in sorted(origem.rglob("*")):
            if not caminho.is_file() or "__pycache__" in caminho.parts:
                continue
            if caminho.name.startswith(".") or caminho.name in ignorar:
                continue
            itens[f"{destino}/{caminho.relative_to(origem).as_posix()}"] = caminho.read_bytes()

    juntar(RAIZ / "frontend", "public", ignorar=("vercel.json",))
    juntar(RAIZ / "backend" / "app", "app")
    for caminho in sorted((RAIZ / "deploy" / "vercel").iterdir()):
        if caminho.is_file():
            itens[caminho.name] = caminho.read_bytes()
    return itens


def main() -> None:
    if not os.getenv("VERCEL_TOKEN"):
        sys.exit("Defina VERCEL_TOKEN (ex.: set -a; . ./.env; set +a).")
    projeto = os.getenv("VERCEL_PROJECT", "colegiomandumbo")
    pacote = ficheiros()
    print(f"A publicar {len(pacote)} ficheiros no projeto «{projeto}»…")
    resultado = pedir(
        "/v13/deployments",
        {
            "name": projeto,
            "files": [
                {
                    "file": caminho,
                    "data": base64.b64encode(conteudo).decode("ascii"),
                    "encoding": "base64",
                }
                for caminho, conteudo in pacote.items()
            ],
            "target": "production",
            "projectSettings": {"framework": "fastapi"},
        },
    )
    print(
        json.dumps(
            {chave: resultado.get(chave) for chave in ("id", "url", "alias", "readyState")},
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
