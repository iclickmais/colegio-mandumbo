"""Armazenamento de objetos: Vercel Blob em produção, disco local em desenvolvimento.

A API do Vercel Blob é falada diretamente por HTTP (sem SDK), para funcionar
também em Python antigo e manter as dependências mínimas.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


class ErroArmazenamento(RuntimeError):
    pass


class ArmazenamentoLocal:
    """Guarda objetos em ficheiros, dentro de uma pasta (desenvolvimento/testes)."""

    def __init__(self, raiz: Path) -> None:
        self.raiz = Path(raiz)

    def _caminho(self, caminho: str) -> Path:
        raiz = self.raiz.resolve()
        alvo = (raiz / caminho).resolve()
        if alvo != raiz and raiz not in alvo.parents:
            raise ErroArmazenamento("Caminho inválido.")
        return alvo

    def escrever(self, caminho: str, conteudo: bytes, content_type: str = "application/octet-stream") -> None:
        alvo = self._caminho(caminho)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(conteudo)

    def ler(self, caminho: str) -> bytes | None:
        alvo = self._caminho(caminho)
        return alvo.read_bytes() if alvo.is_file() else None

    def listar(self, prefixo: str) -> list[dict]:
        raiz = self.raiz.resolve()
        base = self._caminho(prefixo) if prefixo else raiz
        if not base.exists():
            return []
        if base.is_file():
            return [{"pathname": base.relative_to(raiz).as_posix()}]
        return [
            {"pathname": caminho.relative_to(raiz).as_posix()}
            for caminho in sorted(base.rglob("*"))
            if caminho.is_file()
        ]

    def eliminar(self, caminho: str) -> None:
        alvo = self._caminho(caminho)
        if alvo.is_file():
            alvo.unlink()
        pasta = alvo.parent
        raiz = self.raiz.resolve()
        while pasta != raiz and pasta.is_dir() and not any(pasta.iterdir()):
            pasta.rmdir()
            pasta = pasta.parent


class ArmazenamentoBlob:
    """Cliente mínimo do Vercel Blob (loja privada)."""

    BASE = "https://blob.vercel-storage.com"

    def __init__(self, token: str, store_id: str = "") -> None:
        if not token:
            raise ErroArmazenamento("BLOB_READ_WRITE_TOKEN em falta.")
        self.token = token
        self.store_id = store_id

    def _pedido(self, metodo: str, url: str, corpo: bytes | None = None, cabecalhos: dict | None = None) -> bytes:
        headers = {"authorization": f"Bearer {self.token}", "x-api-version": "12"}
        if self.store_id:
            headers["x-vercel-blob-store-id"] = self.store_id
        headers.update(cabecalhos or {})
        pedido = urllib.request.Request(url, data=corpo, headers=headers, method=metodo)
        try:
            with urllib.request.urlopen(pedido, timeout=60) as resposta:
                return resposta.read()
        except urllib.error.HTTPError as erro:
            detalhe = erro.read().decode("utf-8", "replace")[:300]
            raise ErroArmazenamento(f"Vercel Blob: HTTP {erro.code} {detalhe}") from erro

    @staticmethod
    def _json(dados: bytes) -> dict:
        return json.loads(dados or b"{}")

    def escrever(self, caminho: str, conteudo: bytes, content_type: str = "application/octet-stream") -> None:
        url = f"{self.BASE}?{urllib.parse.urlencode({'pathname': caminho})}"
        self._pedido(
            "PUT",
            url,
            corpo=conteudo,
            cabecalhos={
                "x-content-type": content_type,
                "content-type": content_type,
                "x-add-random-suffix": "0",
                "x-allow-overwrite": "1",
                "x-vercel-blob-access": "private",
            },
        )

    def _blobs(self, prefixo: str) -> list[dict]:
        itens: list[dict] = []
        cursor = None
        while True:
            parametros: dict[str, str] = {"limit": "1000"}
            if prefixo:
                parametros["prefix"] = prefixo
            if cursor:
                parametros["cursor"] = cursor
            dados = self._json(
                self._pedido("GET", f"{self.BASE}?{urllib.parse.urlencode(parametros)}")
            )
            itens.extend(dados.get("blobs", []))
            cursor = dados.get("cursor")
            if not dados.get("hasMore") or not cursor:
                return itens

    def listar(self, prefixo: str) -> list[dict]:
        return [
            {"pathname": blob["pathname"], "url": blob.get("url") or blob.get("downloadUrl")}
            for blob in self._blobs(prefixo)
        ]

    def _blob(self, caminho: str) -> dict | None:
        for blob in self._blobs(caminho):
            if blob.get("pathname") == caminho:
                return blob
        return None

    def ler(self, caminho: str) -> bytes | None:
        blob = self._blob(caminho)
        if not blob:
            return None
        url = blob.get("downloadUrl") or blob["url"]
        # Evita ler uma versão em cache do CDN depois de uma atualização.
        separador = "&" if "?" in url else "?"
        return self._pedido("GET", f"{url}{separador}cb={int(time.time() * 1000)}")

    def eliminar(self, caminho: str) -> None:
        blob = self._blob(caminho)
        if not blob:
            return
        corpo = json.dumps({"urls": [blob.get("url") or blob.get("downloadUrl")]}).encode()
        self._pedido(
            "POST",
            f"{self.BASE}/delete",
            corpo=corpo,
            cabecalhos={"content-type": "application/json"},
        )
