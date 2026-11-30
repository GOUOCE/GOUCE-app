from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.modulos.auth.api.http.auth_routes import router as auth_router
from src.modulos.usuarios.interface.http.usuario_routes import router as usuario_router
from src.modulos.usuarios.interface.http.aluno_router import router as aluno_router
from src.modulos.usuarios.interface.http.administrador_routes import router as administrador_router
from src.modulos.usuarios.interface.http.representante_routes import router as representante_router
from src.modulos.motoristas.interface.http.motorista_routes import router as motorista_router
from src.modulos.arquivos.api.http.arquivo_routes import router as arquivo_router
from src.modulos.arquivos.infrastructure.services.minio_client import ensure_bucket_exists
from src.modulos.crud_basicos.interface.http.faculdade_routes import router as faculdade_router
from src.modulos.crud_basicos.interface.http.onibus_routes import router as onibus_router
from src.modulos.crud_basicos.interface.http.bairro_routes import router as bairro_router
from src.modulos.rotas.interface.http.rota_principal_routes import router as rota_principal_router
from src.modulos.rotas.interface.http.rota_complementar_routes import router as rota_complementar_router
from src.modulos.agendamentos.interface.http.agendamento_routes import router as agendamento_router
from src.modulos.alocacao_diaria.interface.http.alocacao_routes import router as alocacao_router
from src.modulos.alocacao_diaria.interface.http.rodizio_routes import router as rodizio_router
from src.modulos.agendamentos.interface.http.agendamento_routes import router as agendamento_router, router_legacy
from src.modulos.avisos.interface.http.aviso_routes import router as aviso_router
from src.modulos.relatorios.interface.http.relatorio_transporte_routes import (
    router as relatorio_transporte_router,
)

app = FastAPI(
    title="API GOUCE",
    version="1.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ensure_bucket_exists()

app.include_router(auth_router)
app.include_router(usuario_router)
app.include_router(arquivo_router)
app.include_router(aluno_router)
app.include_router(administrador_router)
app.include_router(representante_router)
app.include_router(faculdade_router)
app.include_router(onibus_router)
app.include_router(motorista_router)
app.include_router(bairro_router)
app.include_router(rota_principal_router)
app.include_router(rota_complementar_router)
app.include_router(agendamento_router)
app.include_router(alocacao_router)
app.include_router(rodizio_router)
app.include_router(relatorio_transporte_router)
app.include_router(router_legacy)
app.include_router(aviso_router)


@app.get("/health", include_in_schema=False)
async def health_check():
    return {"status": "ok"}
