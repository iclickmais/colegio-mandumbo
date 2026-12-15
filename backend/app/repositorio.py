"""Repositório de matrículas, documentos e mensagens.

Cada registo é um objeto JSON independente no armazenamento (Vercel Blob em
produção), o que evita conflitos de escrita entre pedidos concorrentes e
dispensa base de dados externa.
"""
from __future__ import annotations

import json
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path

from .armazenamento import ArmazenamentoBlob, ArmazenamentoLocal
from .config import (
    BLOB_READ_WRITE_TOKEN,
    BLOB_STORE_ID,
    DATA_DIR,
    VERCEL_OIDC_TOKEN,
)

MATRICULAS = "matriculas/"
CONTACTOS = "contactos/"
DOCUMENTOS = "documentos/"


def agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Repositorio:
    def __init__(self, armazenamento) -> None:
        self.arm = armazenamento

    # -- genéricos ---------------------------------------------------------
    def _ler_json(self, caminho: str) -> dict | None:
        conteudo = self.arm.ler(caminho)
        return json.loads(conteudo) if conteudo else None

    def _escrever_json(self, caminho: str, dados: dict) -> None:
        self.arm.escrever(
            caminho,
            json.dumps(dados, ensure_ascii=False).encode("utf-8"),
            "application/json",
        )

    def _listar_json(self, prefixo: str) -> list[dict]:
        itens = []
        for objeto in self.arm.listar(prefixo):
            caminho = objeto["pathname"]
            if not caminho.endswith(".json"):
                continue
            dados = self._ler_json(caminho)
            if dados is not None:
                itens.append(dados)
        return itens

    # -- matrículas --------------------------------------------------------
    def criar_matricula(self, dados: dict) -> dict:
        dados = dict(dados)
        dados.setdefault("id", dados["protocolo"])
        self._escrever_json(f"{MATRICULAS}{dados['protocolo']}.json", dados)
        return dados

    def obter_matricula(self, identificador: str) -> dict | None:
        return self._ler_json(f"{MATRICULAS}{identificador}.json")

    def listar_matriculas(self) -> list[dict]:
        return sorted(
            self._listar_json(MATRICULAS),
            key=lambda item: (item.get("criado_em") or "", item.get("id") or ""),
            reverse=True,
        )

    def atualizar_matricula(self, identificador: str, alteracoes: dict) -> dict | None:
        dados = self.obter_matricula(identificador)
        if dados is None:
            return None
        dados.update(alteracoes)
        dados["atualizado_em"] = alteracoes.get("atualizado_em") or agora_iso()
        self._escrever_json(f"{MATRICULAS}{identificador}.json", dados)
        return dados

    def eliminar_matricula(self, identificador: str) -> bool:
        if self.obter_matricula(identificador) is None:
            return False
        self.eliminar_documentos(identificador)
        self.arm.eliminar(f"{MATRICULAS}{identificador}.json")
        return True

    # -- documentos --------------------------------------------------------
    def guardar_documento(
        self, protocolo: str, nome_original: str, conteudo: bytes, content_type: str
    ) -> dict:
        extensao = Path(nome_original).suffix.lower().lstrip(".") or "bin"
        caminho = f"{DOCUMENTOS}{protocolo}/{secrets.token_hex(16)}.{extensao}"
        self.arm.escrever(caminho, conteudo, content_type)
        return {
            "nome_original": Path(nome_original).name,
            "caminho": caminho,
            "tamanho": len(conteudo),
            "content_type": content_type,
        }

    def ler_documento(self, caminho: str) -> bytes | None:
        return self.arm.ler(caminho)

    def eliminar_documentos(self, protocolo: str) -> None:
        for objeto in self.arm.listar(f"{DOCUMENTOS}{protocolo}/"):
            self.arm.eliminar(objeto["pathname"])

    # -- mensagens de contacto --------------------------------------------
    def criar_contacto(self, dados: dict) -> dict:
        identificador = f"{int(time.time() * 1000)}-{secrets.token_hex(3)}"
        dados = dict(dados, id=identificador, criado_em=dados.get("criado_em") or agora_iso())
        self._escrever_json(f"{CONTACTOS}{identificador}.json", dados)
        return dados

    def listar_contactos(self) -> list[dict]:
        return sorted(
            self._listar_json(CONTACTOS),
            key=lambda item: item.get("criado_em") or "",
            reverse=True,
        )

    def atualizar_contacto(self, identificador: str, alteracoes: dict) -> dict | None:
        caminho = f"{CONTACTOS}{identificador}.json"
        dados = self._ler_json(caminho)
        if dados is None:
            return None
        dados.update(alteracoes)
        self._escrever_json(caminho, dados)
        return dados

    def eliminar_contacto(self, identificador: str) -> bool:
        caminho = f"{CONTACTOS}{identificador}.json"
        if self._ler_json(caminho) is None:
            return False
        self.arm.eliminar(caminho)
        return True

    # -- backup ------------------------------------------------------------
    def exportar_tudo(self) -> list[tuple[str, bytes]]:
        itens: list[tuple[str, bytes]] = []
        for prefixo in (MATRICULAS, CONTACTOS, DOCUMENTOS):
            for objeto in self.arm.listar(prefixo):
                caminho = objeto["pathname"]
                conteudo = self.arm.ler(caminho)
                if conteudo is not None:
                    itens.append((caminho, conteudo))
        return itens


def _criar_armazenamento():
    # Em produção na Vercel usamos OIDC; localmente não há token e usa-se disco.
    token = VERCEL_OIDC_TOKEN or BLOB_READ_WRITE_TOKEN
    if token:
        return ArmazenamentoBlob(token, BLOB_STORE_ID)
    return ArmazenamentoLocal(Path(DATA_DIR) / "armazenamento")


_repositorio = Repositorio(_criar_armazenamento())


def obter_repositorio() -> Repositorio:
    return _repositorio
