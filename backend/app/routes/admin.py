"""Rotas do painel administrativo (protegidas por token)."""
from __future__ import annotations

import csv
import io
import zipfile
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response

from ..constantes import ESTADOS
from ..limites import limite_login, ip_do_pedido
from ..repositorio import agora_iso, obter_repositorio
from ..schemas import ContactoLidoIn, EstadoIn, LoginIn
from ..seguranca import criar_token, credenciais_validas, token_valido

router = APIRouter(tags=["administração"])


def exigir_admin(authorization: str | None = Header(default=None)) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sessão inválida ou expirada. Volte a entrar.")
    if not token_valido(authorization[7:]):
        raise HTTPException(status_code=401, detail="Sessão inválida ou expirada. Volte a entrar.")


def _matricula_publica(linha: dict) -> dict:
    linha = dict(linha)
    linha["documentos"] = [
        {
            "indice": indice,
            "nome_original": documento.get("nome_original", "Documento"),
            "tamanho": documento.get("tamanho", 0),
        }
        for indice, documento in enumerate(linha.get("documentos") or [])
    ]
    linha["estado_label"] = ESTADOS.get(linha.get("estado", ""), linha.get("estado", ""))
    return linha


@router.post("/admin/login")
def login(request: Request, dados: LoginIn) -> dict:
    chave = ip_do_pedido(request)
    if not limite_login.permitir(chave):
        raise HTTPException(status_code=429, detail="Demasiadas tentativas. Aguarde alguns minutos.")
    if not credenciais_validas(dados.user, dados.password):
        raise HTTPException(status_code=401, detail="Utilizador ou palavra-passe incorretos.")
    token, expira_em = criar_token()
    return {"token": token, "expira_em": expira_em}


@router.get("/admin/estatisticas", dependencies=[Depends(exigir_admin)])
def estatisticas() -> dict:
    repositorio = obter_repositorio()
    matriculas = repositorio.listar_matriculas()
    por_estado = {chave: 0 for chave in ESTADOS}
    for matricula in matriculas:
        estado = matricula.get("estado", "recebida")
        por_estado[estado] = por_estado.get(estado, 0) + 1
    hoje = datetime.now(timezone.utc).date().isoformat()
    recebidos_hoje = sum(1 for m in matriculas if (m.get("criado_em") or "").startswith(hoje))
    mensagens = sum(1 for c in repositorio.listar_contactos() if not c.get("lido"))
    return {
        "total": len(matriculas),
        "hoje": recebidos_hoje,
        "por_estado": por_estado,
        "mensagens_nao_lidas": mensagens,
    }


@router.get("/admin/matriculas", dependencies=[Depends(exigir_admin)])
def listar_matriculas(
    estado: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=120),
    limite: int = Query(default=50, ge=1, le=200),
    deslocamento: int = Query(default=0, ge=0),
) -> dict:
    if estado and estado not in ESTADOS:
        raise HTTPException(status_code=400, detail="Estado inválido.")
    itens = obter_repositorio().listar_matriculas()
    if estado:
        itens = [item for item in itens if item.get("estado") == estado]
    if q:
        termo = q.strip().casefold()
        if termo:
            itens = [
                item
                for item in itens
                if any(
                    termo in str(item.get(campo) or "").casefold()
                    for campo in ("aluno_nome", "encarregado_nome", "protocolo", "telefone")
                )
            ]
    total = len(itens)
    return {
        "total": total,
        "itens": [_matricula_publica(item) for item in itens[deslocamento : deslocamento + limite]],
    }


@router.get("/admin/matriculas/{matricula_id}", dependencies=[Depends(exigir_admin)])
def obter_matricula(matricula_id: str) -> dict:
    linha = obter_repositorio().obter_matricula(matricula_id)
    if linha is None:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada.")
    return _matricula_publica(linha)


@router.patch("/admin/matriculas/{matricula_id}", dependencies=[Depends(exigir_admin)])
def atualizar_estado(matricula_id: str, dados: EstadoIn) -> dict:
    linha = obter_repositorio().atualizar_matricula(
        matricula_id, {"estado": dados.estado, "atualizado_em": agora_iso()}
    )
    if linha is None:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada.")
    return _matricula_publica(linha)


@router.delete("/admin/matriculas/{matricula_id}", dependencies=[Depends(exigir_admin)])
def eliminar_matricula(matricula_id: str) -> dict:
    if not obter_repositorio().eliminar_matricula(matricula_id):
        raise HTTPException(status_code=404, detail="Matrícula não encontrada.")
    return {"eliminada": matricula_id}


@router.get(
    "/admin/matriculas/{matricula_id}/documentos/{indice}",
    dependencies=[Depends(exigir_admin)],
)
def descarregar_documento(matricula_id: str, indice: int) -> Response:
    matricula = obter_repositorio().obter_matricula(matricula_id)
    if matricula is None:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada.")
    documentos = matricula.get("documentos") or []
    if indice < 0 or indice >= len(documentos):
        raise HTTPException(status_code=404, detail="Documento não encontrado.")
    documento = documentos[indice]
    conteudo = obter_repositorio().ler_documento(documento.get("caminho", ""))
    if conteudo is None:
        raise HTTPException(status_code=404, detail="Ficheiro indisponível.")
    nome = documento.get("nome_original") or "documento"
    return Response(
        content=conteudo,
        media_type=documento.get("content_type") or "application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(nome)}"},
    )


@router.get("/admin/contactos", dependencies=[Depends(exigir_admin)])
def listar_contactos(
    lido: bool | None = Query(default=None),
    limite: int = Query(default=50, ge=1, le=200),
) -> dict:
    itens = obter_repositorio().listar_contactos()
    if lido is not None:
        itens = [item for item in itens if bool(item.get("lido")) is lido]
    return {"itens": itens[:limite]}


@router.patch("/admin/contactos/{contacto_id}", dependencies=[Depends(exigir_admin)])
def marcar_contacto(contacto_id: str, dados: ContactoLidoIn) -> dict:
    linha = obter_repositorio().atualizar_contacto(contacto_id, {"lido": dados.lido})
    if linha is None:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.")
    return {"id": contacto_id, "lido": dados.lido}


@router.delete("/admin/contactos/{contacto_id}", dependencies=[Depends(exigir_admin)])
def eliminar_contacto(contacto_id: str) -> dict:
    if not obter_repositorio().eliminar_contacto(contacto_id):
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.")
    return {"eliminada": contacto_id}


@router.get("/admin/backup.zip", dependencies=[Depends(exigir_admin)])
def exportar_backup() -> Response:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as arquivo:
        for caminho, conteudo in obter_repositorio().exportar_tudo():
            arquivo.writestr(caminho, conteudo)
    nome = f"backup-mandumbo-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M')}.zip"
    return Response(
        content=memoria.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{nome}"'},
    )


CABECALHO_CSV = [
    "protocolo",
    "estado",
    "ano_letivo",
    "aluno_nome",
    "data_nascimento",
    "genero",
    "nacionalidade",
    "classe",
    "turno",
    "escola_anterior",
    "encarregado_nome",
    "parentesco",
    "telefone",
    "email",
    "endereco",
    "municipio",
    "observacoes",
    "criado_em",
    "atualizado_em",
]


@router.get("/admin/exportar.csv", dependencies=[Depends(exigir_admin)])
def exportar_csv() -> Response:
    linhas = obter_repositorio().listar_matriculas()
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";")
    escritor.writerow(CABECALHO_CSV)
    for linha in linhas:
        escritor.writerow([linha.get(coluna) if linha.get(coluna) is not None else "" for coluna in CABECALHO_CSV])
    return Response(
        content="\ufeff" + saida.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="matriculas-mandumbo.csv"'},
    )
