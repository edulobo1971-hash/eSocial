from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging_config import setup_logging
from app.modules.auth.routes import router as auth_router
from app.modules.certificados.routes import router as modulo1_router
from app.modules.convites.routes import router as convites_router
from app.modules.extracao.routes import router as modulo2_router
from app.modules.notificacoes.routes import router as notificacoes_router

setup_logging(settings.log_level)

app = FastAPI(title="eSocial API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "esocial-api", "health": "/health", "docs": "/docs"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(notificacoes_router)
app.include_router(auth_router)
app.include_router(convites_router)
app.include_router(modulo1_router)
app.include_router(modulo2_router)
