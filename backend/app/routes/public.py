"""Rotas públicas: matrícula online, consulta de estado e contacto."""
import secrets
from datetime import date
from pathlib import Path
from typing import Annotated, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, Response, UploadFile
from pydantic import ValidationError

from ..config import (
    ALLOWED_UPLOAD_EXTENSIONS,
    ALLOWED_UPLOAD_TYPES,
    ANO_LETIVO,
    MAX_UPLOAD_BYTES,
)
from ..constantes import CLASSES, ESTADOS, GENEROS, NACIONALIDADES, PARENTESCOS, TURNOS
from ..comprovativo import gerar_comprovativo
from ..limites import limite_formularios, ip_do_pedido
from ..repositorio import agora_iso, obter_repositorio
from ..schemas import ContactoIn, MatriculaForm

router = APIRouter(tags=["público"])

ALFABETO_PROTOCOLO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

NOMES_CAMPOS = {
    "aluno_nome": "nome do aluno",
    "data_nascimento": "data de nascimento",
    "genero": "género",
    "nacionalidade": "nacionalidade",
    "classe": "classe",
    "turno": "turno",
    "escola_anterior": "escola anterior",
    "encarregado_nome": "nome do encarregado",
    "parentesco": "parentesco",
    "telefone": "telefone",
    "email": "e-mail",
    "endereco": "endereço",
    "municipio": "município",
    "observacoes": "observações",
    "consentimento": "consentimento",
}


def _ip(request: Request) -> str:
    return ip_do_pedido(request)


def _gerar_protocolo() -> str:
    from datetime import datetime

    sufixo = "".join(secrets.choice(ALFABETO_PROTOCOLO) for _ in range(6))
    return f"CM-{datetime.now().year}-{sufixo}"


def _estado_label(estado: str) -> str:
    return ESTADOS.get(estado, estado)


@router.get("/health")
def health() -> dict:
    return {"estado": "ok"}


@router.get("/info")
def info() -> dict:
    return {
        "nome": "Colégio Mandumbo",
        "ano_letivo": ANO_LETIVO,
        "localizacao": "Estrada Direita da Samba, Luanda, Angola",
        "facebook": "https://www.facebook.com/c.mandumbo",
    }


@router.get("/opcoes")
def opcoes() -> dict:
    return {
        "classes": CLASSES,
        "turnos": TURNOS,
        "generos": GENEROS,
        "nacionalidades": NACIONALIDADES,
        "parentescos": PARENTESCOS,
        "estados": [{"valor": chave, "rotulo": rotulo} for chave, rotulo in ESTADOS.items()],
    }


async def _guardar_documentos(protocolo: str, documentos: list[UploadFile]) -> list[dict]:
    guardados: list[dict] = []
    if not documentos:
        return guardados
    repositorio = obter_repositorio()
    try:
        for documento in documentos:
            if not documento.filename:
                continue
            extensao = Path(documento.filename).suffix.lower().lstrip(".")
            if extensao not in ALLOWED_UPLOAD_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Formato não permitido em «{Path(documento.filename).name}». Aceitamos PDF, JPG, PNG ou WEBP.",
                )
            if documento.content_type not in ALLOWED_UPLOAD_TYPES:
                raise HTTPException(
                    status_code=400,
                    detail=f"Tipo de ficheiro não permitido em «{Path(documento.filename).name}».",
                )
            conteudo = await documento.read(MAX_UPLOAD_BYTES + 1)
            if len(conteudo) > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail=f"«{Path(documento.filename).name}» excede o limite de 5 MB.",
                )
            if not conteudo:
                continue
            guardados.append(
                repositorio.guardar_documento(
                    protocolo,
                    Path(documento.filename).name,
                    conteudo,
                    documento.content_type or "application/octet-stream",
                )
            )
    except Exception:
        repositorio.eliminar_documentos(protocolo)
        raise
    return guardados


@router.post("/matriculas", status_code=201)
async def criar_matricula(
    request: Request,
    aluno_nome: Annotated[str, Form(min_length=3, max_length=120)],
    data_nascimento: Annotated[date, Form()],
    genero: Annotated[str, Form()],
    classe: Annotated[str, Form()],
    turno: Annotated[str, Form()],
    encarregado_nome: Annotated[str, Form(min_length=3, max_length=120)],
    parentesco: Annotated[str, Form()],
    telefone: Annotated[str, Form(min_length=9, max_length=30)],
    endereco: Annotated[str, Form(min_length=5, max_length=240)],
    consentimento: Annotated[bool, Form()],
    nacionalidade: Annotated[str, Form()] = "Angolana",
    escola_anterior: Annotated[Optional[str], Form(max_length=160)] = None,
    email: Annotated[Optional[str], Form(max_length=160)] = None,
    municipio: Annotated[Optional[str], Form(max_length=80)] = None,
    observacoes: Annotated[Optional[str], Form(max_length=1000)] = None,
    documentos: list[UploadFile] = File(default=[]),
) -> dict:
    if not limite_formularios.permitir(f"matricula:{_ip(request)}"):
        raise HTTPException(
            status_code=429,
            detail="Demasiados pedidos. Tente novamente dentro de alguns minutos.",
        )
    try:
        form = MatriculaForm(
            aluno_nome=aluno_nome,
            data_nascimento=data_nascimento,
            genero=genero,
            nacionalidade=nacionalidade,
            classe=classe,
            turno=turno,
            escola_anterior=escola_anterior,
            encarregado_nome=encarregado_nome,
            parentesco=parentesco,
            telefone=telefone,
            email=email,
            endereco=endereco,
            municipio=municipio,
            observacoes=observacoes,
            consentimento=consentimento,
        )
    except ValidationError as erro:
        campos: list[str] = []
        for item in erro.errors():
            chave = item.get("loc", (None,))[-1]
            rotulo = NOMES_CAMPOS.get(chave, str(chave))
            if rotulo not in campos:
                campos.append(rotulo)
        raise HTTPException(
            status_code=422,
            detail=f"Verifique estes campos: {', '.join(campos)}.",
        )
    if not form.consentimento:
        raise HTTPException(
            status_code=422,
            detail="É necessário autorizar o tratamento dos dados para submeter a matrícula.",
        )

    repositorio = obter_repositorio()
    protocolo = _gerar_protocolo()
    while repositorio.obter_matricula(protocolo):
        protocolo = _gerar_protocolo()

    documentos_guardados = await _guardar_documentos(protocolo, documentos)

    agora = agora_iso()
    registo = {
        "id": protocolo,
        "protocolo": protocolo,
        "ano_letivo": ANO_LETIVO,
        "aluno_nome": form.aluno_nome,
        "data_nascimento": form.data_nascimento.isoformat(),
        "genero": form.genero,
        "nacionalidade": form.nacionalidade,
        "classe": form.classe,
        "turno": form.turno,
        "escola_anterior": form.escola_anterior,
        "encarregado_nome": form.encarregado_nome,
        "parentesco": form.parentesco,
        "telefone": form.telefone,
        "email": form.email,
        "endereco": form.endereco,
        "municipio": form.municipio,
        "observacoes": form.observacoes,
        "documentos": documentos_guardados,
        "estado": "recebida",
        "consentimento": True,
        "criado_em": agora,
        "atualizado_em": agora,
    }
    try:
        repositorio.criar_matricula(registo)
    except Exception:
        repositorio.eliminar_documentos(protocolo)
        raise

    return {
        "protocolo": protocolo,
        "estado": "recebida",
        "estado_label": _estado_label("recebida"),
        "criado_em": agora,
        "ano_letivo": ANO_LETIVO,
        "mensagem": "Matrícula submetida com sucesso. Guarde o número de protocolo.",
    }


@router.get("/matriculas/consulta")
def consultar_matricula(
    protocolo: str = Query(min_length=5, max_length=40),
    telefone: str = Query(min_length=9, max_length=30),
) -> dict:
    linha = _matricula_verificada(protocolo, telefone)
    return {
        "protocolo": linha["protocolo"],
        "aluno_nome": linha["aluno_nome"],
        "classe": linha["classe"],
        "ano_letivo": linha["ano_letivo"],
        "estado": linha["estado"],
        "estado_label": _estado_label(linha["estado"]),
        "criado_em": linha["criado_em"],
        "atualizado_em": linha["atualizado_em"],
    }


def _matricula_verificada(protocolo: str, telefone: str) -> dict:
    protocolo = protocolo.strip().upper()
    digitos = "".join(c for c in telefone if c.isdigit())[-9:]
    linha = obter_repositorio().obter_matricula(protocolo)
    if linha is None:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada. Confirme o protocolo e o telefone.")
    telefone_guardado = "".join(c for c in (linha.get("telefone") or "") if c.isdigit())[-9:]
    if not digitos or digitos != telefone_guardado:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada. Confirme o protocolo e o telefone.")
    return linha


@router.get("/matriculas/{protocolo}/comprovativo")
def comprovativo(
    protocolo: str,
    telefone: str = Query(min_length=9, max_length=30),
) -> Response:
    linha = _matricula_verificada(protocolo, telefone)
    return Response(
        content=gerar_comprovativo(linha),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="comprovativo-{linha["protocolo"]}.pdf"'
        },
    )


@router.post("/contacto", status_code=201)
def enviar_contacto(request: Request, dados: ContactoIn) -> dict:
    if not limite_formularios.permitir(f"contacto:{_ip(request)}"):
        raise HTTPException(
            status_code=429,
            detail="Demasiados pedidos. Tente novamente dentro de alguns minutos.",
        )
    if dados.website:
        # Honeypot preenchido: fingimos sucesso e descartamos.
        return {"mensagem": "Mensagem recebida. Obrigado pelo contacto."}
    obter_repositorio().criar_contacto(
        {
            "nome": dados.nome,
            "email": dados.email,
            "telefone": dados.telefone,
            "assunto": dados.assunto,
            "mensagem": dados.mensagem,
            "lido": False,
        }
    )
    return {"mensagem": "Mensagem recebida. Obrigado pelo contacto."}
