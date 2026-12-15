"""Testes da API pública e do painel administrativo."""
from __future__ import annotations

import io
import zipfile

PDF = b"%PDF-1.4 documento de teste"


def _criar(cliente, dados, ficheiros=None):
    return cliente.post("/api/matriculas", data=dados, files=ficheiros or [])


def test_health_e_opcoes(cliente):
    assert cliente.get("/api/health").json() == {"estado": "ok"}
    opcoes = cliente.get("/api/opcoes").json()
    assert "7.ª classe" in opcoes["classes"]
    assert opcoes["turnos"] == ["Manhã", "Tarde"]
    assert any(e["valor"] == "aprovada" for e in opcoes["estados"])


def test_matricula_completa_e_consulta(cliente, dados_matricula):
    ficheiros = [
        ("documentos", ("certidao.pdf", PDF, "application/pdf")),
        ("documentos", ("foto.png", b"\x89PNG\r\n\x1a\n ficticio", "image/png")),
    ]
    resposta = _criar(cliente, dados_matricula, ficheiros)
    assert resposta.status_code == 201, resposta.text
    corpo = resposta.json()
    assert corpo["protocolo"].startswith("CM-")
    assert corpo["estado"] == "recebida"

    consulta = cliente.get(
        "/api/matriculas/consulta",
        params={"protocolo": corpo["protocolo"], "telefone": "923 456 789"},
    )
    assert consulta.status_code == 200
    assert consulta.json()["aluno_nome"] == "Ana Maria Fernandes"
    assert consulta.json()["estado_label"] == "Recebida"

    errada = cliente.get(
        "/api/matriculas/consulta",
        params={"protocolo": corpo["protocolo"], "telefone": "900 000 000"},
    )
    assert errada.status_code == 404


def test_matricula_sem_consentimento(cliente, dados_matricula):
    dados_matricula["consentimento"] = "false"
    resposta = _criar(cliente, dados_matricula)
    assert resposta.status_code == 422


def test_matricula_classe_invalida(cliente, dados_matricula):
    dados_matricula["classe"] = "14.ª classe"
    resposta = _criar(cliente, dados_matricula)
    assert resposta.status_code == 422


def test_matricula_ficheiro_invalido(cliente, dados_matricula):
    resposta = _criar(
        cliente,
        dados_matricula,
        [("documentos", ("virus.exe", b"MZ", "application/octet-stream"))],
    )
    assert resposta.status_code == 400


def test_contacto_e_listagem_admin(cliente, token_admin):
    resposta = cliente.post(
        "/api/contacto",
        json={
            "nome": "Joana Paulo",
            "email": "joana@exemplo.ao",
            "telefone": "+244 912 345 678",
            "assunto": "Informações sobre matrícula",
            "mensagem": "Gostaria de saber os documentos necessários para a 1.ª classe.",
        },
    )
    assert resposta.status_code == 201, resposta.text
    cabecalho = {"Authorization": f"Bearer {token_admin}"}
    mensagens = cliente.get("/api/admin/contactos", headers=cabecalho).json()["itens"]
    assert len(mensagens) == 1
    assert mensagens[0]["lido"] == 0
    marcada = cliente.patch(
        f"/api/admin/contactos/{mensagens[0]['id']}", json={"lido": True}, headers=cabecalho
    )
    assert marcada.status_code == 200
    assert cliente.get("/api/admin/contactos", headers=cabecalho).json()["itens"][0]["lido"] == 1


def test_login_e_protecao(cliente):
    assert cliente.post("/api/admin/login", json={"user": "secretaria-teste", "password": "errada"}).status_code == 401
    assert cliente.post("/api/admin/login", json={"user": "outro", "password": "segredo-de-teste"}).status_code == 401
    assert cliente.get("/api/admin/matriculas").status_code == 401
    assert cliente.get("/api/admin/matriculas", headers={"Authorization": "Bearer falso"}).status_code == 401
    certo = cliente.post("/api/admin/login", json={"user": "secretaria-teste", "password": "segredo-de-teste"})
    assert certo.status_code == 200
    assert certo.json()["token"]


def test_fluxo_admin_completo(cliente, dados_matricula, token_admin):
    protocolo = _criar(cliente, dados_matricula).json()["protocolo"]
    cabecalho = {"Authorization": f"Bearer {token_admin}"}

    lista = cliente.get("/api/admin/matriculas", headers=cabecalho).json()
    assert lista["total"] == 1
    matricula = lista["itens"][0]
    assert matricula["protocolo"] == protocolo
    assert matricula["estado_label"] == "Recebida"

    atualizada = cliente.patch(
        f"/api/admin/matriculas/{matricula['id']}",
        json={"estado": "em_analise"},
        headers=cabecalho,
    )
    assert atualizada.status_code == 200
    assert atualizada.json()["estado"] == "em_analise"

    invalido = cliente.patch(
        f"/api/admin/matriculas/{matricula['id']}",
        json={"estado": "inventado"},
        headers=cabecalho,
    )
    assert invalido.status_code == 422

    estatisticas = cliente.get("/api/admin/estatisticas", headers=cabecalho).json()
    assert estatisticas["total"] == 1
    assert estatisticas["por_estado"]["em_analise"] == 1

    filtrada = cliente.get(
        "/api/admin/matriculas", params={"estado": "recebida"}, headers=cabecalho
    ).json()
    assert filtrada["total"] == 0

    csv = cliente.get("/api/admin/exportar.csv", headers=cabecalho)
    assert csv.status_code == 200
    assert "protocolo" in csv.text
    assert protocolo in csv.text


def test_documento_protegido(cliente, dados_matricula, token_admin):
    resposta = _criar(
        cliente,
        dados_matricula,
        [("documentos", ("boletim.pdf", PDF, "application/pdf"))],
    )
    matricula_id = cliente.get(
        "/api/admin/matriculas",
        headers={"Authorization": f"Bearer {token_admin}"},
    ).json()["itens"][0]["id"]

    assert cliente.get(f"/api/admin/matriculas/{matricula_id}/documentos/0").status_code == 401
    descarregado = cliente.get(
        f"/api/admin/matriculas/{matricula_id}/documentos/0",
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert descarregado.status_code == 200
    assert descarregado.content.startswith(b"%PDF")


def test_pagina_inicial_servida(cliente):
    resposta = cliente.get("/")
    assert resposta.status_code == 200
    assert "Colégio Mandumbo" in resposta.text


def test_eliminar_matricula(cliente, dados_matricula, token_admin):
    protocolo = _criar(cliente, dados_matricula).json()["protocolo"]
    cabecalho = {"Authorization": f"Bearer {token_admin}"}
    eliminada = cliente.delete(f"/api/admin/matriculas/{protocolo}", headers=cabecalho)
    assert eliminada.status_code == 200
    assert cliente.get("/api/admin/matriculas", headers=cabecalho).json()["total"] == 0
    assert cliente.delete(f"/api/admin/matriculas/{protocolo}", headers=cabecalho).status_code == 404


def test_eliminar_contacto(cliente, token_admin):
    resposta = cliente.post(
        "/api/contacto",
        json={"nome": "Teste", "assunto": "Assunto", "mensagem": "Mensagem de teste válida."},
    )
    assert resposta.status_code == 201
    cabecalho = {"Authorization": f"Bearer {token_admin}"}
    contacto = cliente.get("/api/admin/contactos", headers=cabecalho).json()["itens"][0]
    assert cliente.delete(f"/api/admin/contactos/{contacto['id']}", headers=cabecalho).status_code == 200
    assert cliente.get("/api/admin/contactos", headers=cabecalho).json()["itens"] == []


def test_comprovativo_pdf(cliente, dados_matricula):
    protocolo = _criar(cliente, dados_matricula).json()["protocolo"]
    resposta = cliente.get(
        f"/api/matriculas/{protocolo}/comprovativo", params={"telefone": "923 456 789"}
    )
    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("application/pdf")
    assert resposta.content.startswith(b"%PDF")
    errado = cliente.get(
        f"/api/matriculas/{protocolo}/comprovativo", params={"telefone": "900 000 000"}
    )
    assert errado.status_code == 404


def test_backup_zip(cliente, dados_matricula, token_admin):
    _criar(
        cliente,
        dados_matricula,
        [("documentos", ("boletim.pdf", PDF, "application/pdf"))],
    )
    cliente.post(
        "/api/contacto",
        json={"nome": "Joana", "assunto": "Info", "mensagem": "Mensagem para o backup."},
    )
    cabecalho = {"Authorization": f"Bearer {token_admin}"}
    assert cliente.get("/api/admin/backup.zip").status_code == 401
    resposta = cliente.get("/api/admin/backup.zip", headers=cabecalho)
    assert resposta.status_code == 200
    assert resposta.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(resposta.content)) as arquivo:
        nomes = arquivo.namelist()
    assert any(nome.startswith("matriculas/") for nome in nomes)
    assert any(nome.startswith("contactos/") for nome in nomes)
    assert any(nome.startswith("documentos/") for nome in nomes)


def test_pagina_404_personalizada(cliente):
    resposta = cliente.get("/pagina-que-nao-existe")
    assert resposta.status_code == 404
    assert "Página não encontrada" in resposta.text
    assert cliente.get("/api/pagina-que-nao-existe").status_code == 404


def test_cors_para_o_site_publicado(cliente):
    resposta = cliente.options(
        "/api/contacto",
        headers={
            "Origin": "https://colegiomandumbo.vercel.app",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert resposta.status_code == 200
    assert resposta.headers["access-control-allow-origin"] == "https://colegiomandumbo.vercel.app"
