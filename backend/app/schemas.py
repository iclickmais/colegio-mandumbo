"""Esquemas de validação da API."""
from __future__ import annotations

import re
from datetime import date

from pydantic import BaseModel, Field, field_validator

from .constantes import (
    CLASSES,
    ESTADOS,
    GENEROS,
    NACIONALIDADES,
    PARENTESCOS,
    TURNOS,
)

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def _limpar(valor: object) -> object:
    return valor.strip() if isinstance(valor, str) else valor


def _validar_telefone(valor: str) -> str:
    valor = valor.strip()
    digitos = "".join(c for c in valor if c.isdigit())
    if len(digitos) < 9:
        raise ValueError("Indique um número de telefone válido (mínimo 9 dígitos).")
    if len(digitos) > 15:
        raise ValueError("Número de telefone demasiado longo.")
    return valor


class MatriculaForm(BaseModel):
    aluno_nome: str = Field(min_length=3, max_length=120)
    data_nascimento: date
    genero: str
    nacionalidade: str = "Angolana"
    classe: str
    turno: str
    escola_anterior: str | None = Field(default=None, max_length=160)
    encarregado_nome: str = Field(min_length=3, max_length=120)
    parentesco: str
    telefone: str = Field(min_length=9, max_length=30)
    email: str | None = Field(default=None, max_length=160)
    endereco: str = Field(min_length=5, max_length=240)
    municipio: str | None = Field(default=None, max_length=80)
    observacoes: str | None = Field(default=None, max_length=1000)
    consentimento: bool = False

    @field_validator("aluno_nome", "encarregado_nome", "endereco", "classe", "turno", mode="before")
    @classmethod
    def campos_obrigatorios(cls, valor: object) -> object:
        return _limpar(valor)

    @field_validator("escola_anterior", "municipio", "observacoes", "email", mode="before")
    @classmethod
    def campos_opcionais(cls, valor: object) -> object:
        valor = _limpar(valor)
        if isinstance(valor, str) and not valor:
            return None
        return valor

    @field_validator("genero")
    @classmethod
    def genero_valido(cls, valor: str) -> str:
        if valor not in GENEROS:
            raise ValueError("Género inválido.")
        return valor

    @field_validator("nacionalidade")
    @classmethod
    def nacionalidade_valida(cls, valor: str) -> str:
        if valor not in NACIONALIDADES:
            raise ValueError("Nacionalidade inválida.")
        return valor

    @field_validator("classe")
    @classmethod
    def classe_valida(cls, valor: str) -> str:
        if valor not in CLASSES:
            raise ValueError("Classe inválida.")
        return valor

    @field_validator("turno")
    @classmethod
    def turno_valido(cls, valor: str) -> str:
        if valor not in TURNOS:
            raise ValueError("Turno inválido.")
        return valor

    @field_validator("parentesco")
    @classmethod
    def parentesco_valido(cls, valor: str) -> str:
        if valor not in PARENTESCOS:
            raise ValueError("Parentesco inválido.")
        return valor

    @field_validator("telefone")
    @classmethod
    def telefone_valido(cls, valor: str) -> str:
        return _validar_telefone(valor)

    @field_validator("email")
    @classmethod
    def email_valido(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        if not _EMAIL.match(valor):
            raise ValueError("Endereço de e-mail inválido.")
        return valor.lower()

    @field_validator("data_nascimento")
    @classmethod
    def data_plausivel(cls, valor: date) -> date:
        hoje = date.today()
        if valor >= hoje:
            raise ValueError("A data de nascimento tem de ser anterior a hoje.")
        idade = hoje.year - valor.year - ((hoje.month, hoje.day) < (valor.month, valor.day))
        if idade < 2 or idade > 30:
            raise ValueError("Data de nascimento fora do intervalo esperado.")
        return valor


class ContactoIn(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: str | None = Field(default=None, max_length=160)
    telefone: str | None = Field(default=None, max_length=30)
    assunto: str = Field(min_length=3, max_length=160)
    mensagem: str = Field(min_length=10, max_length=2000)
    website: str | None = Field(default=None, max_length=200)  # honeypot

    @field_validator("nome", "assunto", "mensagem", mode="before")
    @classmethod
    def limpar_campos(cls, valor: object) -> object:
        return _limpar(valor)

    @field_validator("email", "telefone", "website", mode="before")
    @classmethod
    def limpar_opcionais(cls, valor: object) -> object:
        valor = _limpar(valor)
        if isinstance(valor, str) and not valor:
            return None
        if isinstance(valor, str):
            return valor[:200]
        return valor

    @field_validator("email")
    @classmethod
    def email_contacto_valido(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        if not _EMAIL.match(valor):
            raise ValueError("Endereço de e-mail inválido.")
        return valor.lower()

    @field_validator("telefone")
    @classmethod
    def telefone_contacto_valido(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        return _validar_telefone(valor)


class LoginIn(BaseModel):
    user: str | None = Field(default=None, max_length=120)
    password: str = Field(min_length=1, max_length=200)


class EstadoIn(BaseModel):
    estado: str

    @field_validator("estado")
    @classmethod
    def estado_valido(cls, valor: str) -> str:
        if valor not in ESTADOS:
            raise ValueError("Estado inválido.")
        return valor


class ContactoLidoIn(BaseModel):
    lido: bool
