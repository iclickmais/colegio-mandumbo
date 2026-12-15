"""Aplicação FastAPI do Colégio Mandumbo: API + site estático."""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import CORS_ORIGINS, FRONTEND_DIR, PALAVRA_PASSE_PADRAO, SECRET_KEY_GERADA
from .routes import admin, public

logger = logging.getLogger("colegio-mandumbo")

CSP = (
    "default-src 'self' blob:; "
    "img-src 'self' data:; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "frame-src https://www.google.com; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "object-src 'none'"
)


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    if PALAVRA_PASSE_PADRAO:
        logger.warning(
            "ADMIN_PASSWORD não foi definida: o acesso ao painel administrativo "
            "está desativado até definires uma palavra-passe."
        )
    if SECRET_KEY_GERADA:
        logger.warning(
            "SECRET_KEY não foi definida: foi gerada uma chave temporária. "
            "As sessões administrativas terminam quando o servidor reiniciar."
        )
    yield


app = FastAPI(
    title="Colégio Mandumbo",
    description="Site oficial e plataforma de matrícula online do Colégio Mandumbo, Luanda.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=ciclo_de_vida,
)


@app.middleware("http")
async def cabecalhos_de_seguranca(request: Request, call_next):
    resposta = await call_next(request)
    resposta.headers["Content-Security-Policy"] = CSP
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    resposta.headers["X-Frame-Options"] = "DENY"
    resposta.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resposta.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return resposta


app.include_router(public.router, prefix="/api")
app.include_router(admin.router, prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)


@app.get("/admin", include_in_schema=False)
def atalho_admin() -> RedirectResponse:
    return RedirectResponse("/admin.html")


@app.get("/matricula", include_in_schema=False)
def atalho_matricula() -> RedirectResponse:
    return RedirectResponse("/matricula.html")


@app.get("/sobre", include_in_schema=False)
def atalho_sobre() -> RedirectResponse:
    return RedirectResponse("/sobre.html")


@app.get("/ensino", include_in_schema=False)
def atalho_ensino() -> RedirectResponse:
    return RedirectResponse("/ensino.html")


@app.get("/contacto", include_in_schema=False)
def atalho_contacto() -> RedirectResponse:
    return RedirectResponse("/contacto.html")


def _pagina_404() -> Path | None:
    for base in (FRONTEND_DIR, Path("public")):
        ficheiro = base / "404.html"
        if ficheiro.is_file():
            return ficheiro
    return None


@app.exception_handler(StarletteHTTPException)
async def erro_http(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and not request.url.path.startswith(("/api", "/admin")):
        pagina = _pagina_404()
        if pagina:
            return FileResponse(pagina, status_code=404, media_type="text/html")
        return HTMLResponse(
            "<h1>Página não encontrada</h1><p>Volte ao <a href='/'>site do Colégio Mandumbo</a>.</p>",
            status_code=404,
        )
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="site") if (
    FRONTEND_DIR.is_dir() and not os.getenv("VERCEL")
) else None
