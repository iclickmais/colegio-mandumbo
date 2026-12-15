# Colégio Mandumbo · Site oficial e Matrícula Online

Site institucional completo com **matrícula online** e **painel da secretaria** para o
Colégio Mandumbo (Estrada Direita da Samba, Luanda, Angola).

**Online:** <https://colegiomandumbo.vercel.app>

- Site público: início, o colégio, ensino, matrícula online e contacto.
- Matrícula em 4 passos, com anexo de documentos, protocolo e consulta de estado.
- Painel protegido por palavra-passe para gerir pedidos, mudar estados, descarregar
  documentos, ler/eliminar mensagens e exportar CSV.
- Fotografias e logótipo oficiais da página do colégio no Facebook.
- Frontend em HTML/CSS/JS puros; backend FastAPI.
- Comprovativo PDF, backup ZIP, sitemap/robots, Open Graph, dados estruturados e página 404.

---

## 1. Arquitetura

```
┌────────────────────────── Vercel ──────────────────────────┐
│  public/  (CDN)          FastAPI (Vercel Function)          │
│  HTML · CSS · JS  ──►  /api/*  ·  /admin  ·  /matricula ...  │
│                              │                              │
│                              ▼                              │
│                  Vercel Blob (loja privada)                 │
│      matriculas/*.json · contactos/*.json · documentos/*     │
└────────────────────────────────────────────────────────────┘
```

- **Sem base de dados externa:** cada matrícula/mensagem é um objeto JSON independente
  no Blob. Escritas concorrentes não se sobrepõem, e não há servidor de base de dados
  para manter.
- **Documentos** enviados ficam em `documentos/<protocolo>/` e só são servidos pelo
  backend a sessões administrativas autenticadas.
- Em desenvolvimento/testes, o mesmo repositório usa **disco local** em
  `data/armazenamento/` (não precisa de conta na Vercel).
- O Vercel Blob tem consistência eventual: uma alteração de estado pode demorar alguns
  segundos a aparecer noutra leitura. O painel aguarda antes de recarregar.

---

## 2. Como correr localmente

**Requisitos:** Python 3.11+ (funciona em 3.9 com `eval_type_backport`), sem Node.js.

```bash
cd colegio-mandumbo
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements-dev.txt
backend/.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Abra <http://127.0.0.1:8000>. Atalhos com `make`:

```bash
make instalar   # cria a venv e instala dependências
make dev        # servidor com auto-reload
make testar     # suite de testes
```

### Com Docker

```bash
cp .env.example .env
docker compose up --build
```

---

## 3. Configuração (`.env`)

| Variável | Omissão | Descrição |
|---|---|---|
| `ADMIN_PASSWORD` | — (obrigatória) | Palavra-passe do painel. Sem ela o painel fica desativado. |
| `SECRET_KEY` | gerada ao arrancar | Chave de assinatura das sessões do painel. |
| `TOKEN_TTL_HOURS` | `8` | Validade da sessão administrativa. |
| `ANO_LETIVO` | `2026/2027` | Mostrado no site e guardado em cada pedido. |
| `BLOB_READ_WRITE_TOKEN` | — | Injetado automaticamente pela loja Vercel Blob ligada ao projeto. |
| `BLOB_STORE_ID` | — | ID da loja Blob (`store_…`). Necessário com autenticação OIDC. |
| `CORS_ORIGINS` | localhost + domínio Vercel | Origens autorizadas a chamar a API. |
| `DATA_DIR` | `./data` | Armazenamento local em desenvolvimento. |
| `MAX_UPLOAD_BYTES` | `5242880` (5 MB) | Limite por documento. |
| `ENVIRONMENT` | `development` | Use `production` no servidor público. |

Gerar segredos:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 4. Matrícula online

1. O encarregado preenche os dados do aluno, do encarregado e anexa documentos
   (PDF/JPG/PNG/WEBP até 5 MB).
2. Ao submeter, o pedido é guardado e é gerado um **protocolo** `CM-2026-XXXXXX`.
3. Em **Consultar estado**, introduz o protocolo **e o telefone** usados na submissão.
4. A secretaria analisa no painel e atualiza o estado: recebida, em análise,
   documentos pendentes, aprovada, lista de espera ou não aceite.

---

## 5. Painel da secretaria

- Endereço: <https://colegiomandumbo.vercel.app/admin>
- A palavra-passe está em `.env` (`ADMIN_PASSWORD`) e também nas variáveis do projeto na Vercel.

Inclui estatísticas, pesquisa e filtro por estado, ficha completa, download de
documentos, alteração de estado, eliminação de pedidos e exportação CSV compatível
com Excel. As mensagens do formulário de contacto aparecem no mesmo painel, com
atalhos para responder por e-mail ou WhatsApp.

---

## 6. API

Documentação interativa: `/api/docs` (ex.: <https://colegiomandumbo.vercel.app/api/docs>).

| Método | Caminho | Acesso | Descrição |
|---|---|---|---|
| `GET` | `/api/health` | público | Estado do serviço. |
| `GET` | `/api/info` | público | Nome, ano letivo e localização. |
| `GET` | `/api/opcoes` | público | Classes, turnos, géneros, parentescos e estados. |
| `POST` | `/api/matriculas` | público | Cria um pedido (multipart: campos + documentos). |
| `GET` | `/api/matriculas/consulta` | público | Consulta por protocolo + telefone. |
| `GET` | `/api/matriculas/{protocolo}/comprovativo` | público* | Comprovativo PDF (protocolo + telefone). |
| `POST` | `/api/contacto` | público | Envia mensagem de contacto. |
| `POST` | `/api/admin/login` | público | Devolve token de sessão (8 tentativas/5 min). |
| `GET` | `/api/admin/estatisticas` | admin | Contadores do painel. |
| `GET` | `/api/admin/matriculas` | admin | Lista/pesquisa (`estado`, `q`, `limite`, `deslocamento`). |
| `GET` | `/api/admin/matriculas/{id}` | admin | Ficha completa. |
| `PATCH` | `/api/admin/matriculas/{id}` | admin | Muda o estado. |
| `DELETE` | `/api/admin/matriculas/{id}` | admin | Elimina o pedido e os documentos. |
| `GET` | `/api/admin/matriculas/{id}/documentos/{indice}` | admin | Descarrega um documento. |
| `GET` | `/api/admin/contactos` | admin | Mensagens recebidas. |
| `PATCH` | `/api/admin/contactos/{id}` | admin | Marca como lida/nova. |
| `DELETE` | `/api/admin/contactos/{id}` | admin | Elimina a mensagem. |
| `GET` | `/api/admin/exportar.csv` | admin | Exportação CSV de todas as matrículas. |
| `GET` | `/api/admin/backup.zip` | admin | Backup completo (JSON + documentos) em ZIP. |

Autenticação do painel: `Authorization: Bearer <token>` (token HMAC, válido por
`TOKEN_TTL_HOURS`).

---

## 7. Publicação na Vercel

O projeto `colegiomandumbo` está ligado à loja Vercel Blob (região `cpt1`) e ao
domínio **colegiomandumbo.vercel.app**.

Para backup dos dados (a partir de qualquer máquina com as credenciais):

```bash
set -a; . ./.env; set +a
python3 scripts/backup_blob.py          # guarda em ./backups/
```

Para republicar após alterações:

```bash
cd colegio-mandumbo
set -a; . ./.env; set +a      # VERCEL_TOKEN no .env (nunca versionado)
python3 scripts/deploy_vercel.py
```

O script monta o pacote (`public/` + `app/` + entrypoint `main.py` + `pyproject.toml`)
e envia-o pela API, sem precisar da CLI. A configuração do deployment está em
`deploy/vercel/`.

Variáveis configuradas no projeto da Vercel: `BLOB_STORE_ID`, `ADMIN_PASSWORD`,
`SECRET_KEY`, `CORS_ORIGINS`, `ENVIRONMENT` e `BLOB_READ_WRITE_TOKEN` (injetado pela
loja Blob).

> Em produção a autenticação no Blob usa o token **OIDC** que a Vercel injeta na
> função; localmente não existe OIDC e o armazenamento é em disco.

---

## 8. Estrutura

```
colegio-mandumbo/
├── backend/
│   ├── app/
│   │   ├── main.py            FastAPI + cabeçalhos de segurança
│   │   ├── config.py          configuração por variáveis de ambiente
│   │   ├── armazenamento.py   Vercel Blob (HTTP) ou disco local
│   │   ├── repositorio.py     matrículas, documentos e mensagens em JSON
│   │   ├── schemas.py         validação Pydantic
│   │   ├── seguranca.py       tokens HMAC do painel
│   │   ├── limites.py         limitação de pedidos
│   │   ├── constantes.py      classes, turnos, estados
│   │   └── routes/            API pública e administrativa
│   └── tests/                 13 testes (pytest)
├── frontend/
│   ├── index.html · sobre.html · ensino.html · matricula.html · contacto.html
│   ├── admin.html
│   └── assets/               css · js · imagens oficiais
├── deploy/vercel/            main.py · pyproject.toml · vercel.json
├── scripts/deploy_vercel.py
├── Dockerfile · docker-compose.yml · Makefile · .env.example
└── README.md
```

---

## 9. Testes

```bash
cd backend
.venv/bin/python -m pytest -q
```

Cobrem: páginas servidas, matrícula com/sem documentos, validações, consulta,
contacto, login e proteção do painel, listagem/filtros, mudança de estado,
estatísticas, CSV, backup ZIP, comprovativo PDF, página 404, download protegido,
eliminação de pedidos e de mensagens, e CORS.

---

## 10. Conteúdos a confirmar com o colégio

- **Morada e contactos:** Estrada Direita da Samba, Luanda · 923 303 464 ·
  WhatsApp +244 923 296 438 · facebook.com/c.mandumbo.
- **27 anos:** expressão da apresentação oficial do colégio. Atualizar se o ano de
  fundação for divulgado.
- **Níveis de ensino:** a página “Ensino” apresenta pré-escolar, primário e
  secundário como etapas genéricas. Remover as que não existam.
- **Fotografias:** são imagens públicas da página oficial. Substituir por fotografias
  autorizadas em alta resolução e com consentimento de imagem, quando possível.
- **Valores de matrícula, horários e calendário:** não constam no site por não serem
  públicos. Acrescentar quando o colégio indicar.
- **E-mail oficial:** não existe e-mail público na página; o site usa telefone e
  WhatsApp.

---

## 11. Segurança e privacidade

- Segredos apenas em variáveis de ambiente (`.env` está no `.gitignore`).
- Tokens de sessão com prazo; a palavra-passe nunca é guardada no browser.
- Limitação de tentativas de login e de submissões por IP.
- Validação server-side com Pydantic; caminhos de ficheiros validados no armazenamento.
- Documentos privados fora do CDN público, servidos só com autenticação.
- Cabeçalhos CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy` e
  `Permissions-Policy`.
- Honeypot no formulário de contacto.
- Tratando-se de dados de menores, defina e publique a política de privacidade
  definitiva do colégio antes de recolher dados reais em produção.

---

## 12. Créditos

- Fotografias e logótipo: página oficial [Colégio Mandumbo](https://www.facebook.com/c.mandumbo).
- Tipografia: [Bricolage Grotesque](https://fonts.google.com/specimen/Bricolage+Grotesque) e
  [Inter](https://fonts.google.com/specimen/Inter) (Google Fonts).
- Ícones e composições: SVG desenhados para este projeto.

Feito com FastAPI, Vercel Blob e HTML/CSS/JS puros.
