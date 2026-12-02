from functools import wraps
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session

from src.modulos.avisos.application.dtos.aviso_dto import (
    AtualizarAvisoDTO,
    AvisoResponseDTO,
    CriarAvisoDTO,
    NotificacaoAvisoResponseDTO,
    OperacaoAvisoResponseDTO,
    OperacaoDispositivoResponseDTO,
    RegistrarDispositivoDTO,
    RemoverDispositivoDTO,
)
from src.modulos.avisos.application.use_cases.gerenciar_avisos_use_case import (
    AvisoNaoEncontradoError,
    AvisoValidationError,
    GerenciarAvisosUseCase,
)
from src.modulos.avisos.infrastructure.repositories.aviso_repository import (
    AvisoRepository,
)
from src.modulos.avisos.infrastructure.services.notificacao_push_service import (
    NotificacaoPushService,
)
from src.modulos.avisos.infrastructure.services.push_dispatcher import (
    PushDispatcher,
    get_dispatcher,
)
from src.shared.auth.dependencies import (
    require_roles,
    verify_any_user,
    verify_student_standard_access,
)
from src.shared.enums.cargo_enum import CargoEnum
from src.shared.http.validation import validation_details
from src.shared.infrastructure.db import get_session


def _error_response(status_code: int, code: str, message: str, details=None):
    error = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": error},
    )


def _mensagem_campo_aviso(error: dict, field: str | None) -> str | None:
    """Mensagens em português específicas para os campos de aviso."""
    if field == "apos_id" and error.get("type") in {"greater_than_equal", "greater_than"}:
        return "O identificador de referência deve ser um número inteiro não negativo."
    if field == "limite" and error.get("type") in {"greater_than_equal", "greater_than"}:
        return "O limite deve ser um número inteiro de 1 a 50."

    if field == "token":
        if error.get("type") == "missing":
            return "Token do aparelho é obrigatório."
        return "Token do aparelho inválido."
    if field == "plataforma":
        if error.get("type") == "missing":
            return "Plataforma é obrigatória."
        return "A plataforma deve ser android ou ios."

    if field not in {"titulo", "descricao", "conteudo"}:
        return None

    is_titulo = field == "titulo"
    rotulo = "Título" if is_titulo else "Descrição"
    obrigatorio = "Título é obrigatório." if is_titulo else "Descrição é obrigatória."

    error_type = error.get("type")
    context = error.get("ctx") or {}
    input_val = error.get("input")

    if error_type == "missing" or (error_type == "string_type" and input_val is None):
        return obrigatorio

    if error_type == "string_too_short":
        if isinstance(input_val, str) and not input_val.strip():
            return obrigatorio
        min_len = context.get("min_length", 3)
        if is_titulo:
            return f"O título deve ter pelo menos {min_len} caracteres."
        return f"A descrição deve ter pelo menos {min_len} caracteres."

    if error_type == "string_too_long":
        max_len = context.get("max_length")
        if is_titulo:
            return f"O título deve ter no máximo {max_len} caracteres."
        return f"A descrição deve ter no máximo {max_len} caracteres."

    if error_type == "string_type":
        return f"{rotulo} deve ser um texto válido."

    return None


def _detalhes_validacao_aviso(errors: list[dict]) -> list[dict]:
    details = validation_details(errors)
    for error, detail in zip(errors, details):
        if error.get("type") == "extra_forbidden":
            detail["message"] = "Campo não permitido."
            continue
        mensagem = _mensagem_campo_aviso(error, detail["field"])
        if mensagem is not None:
            if detail["field"] == "conteudo":
                detail["field"] = "descricao"
            detail["message"] = mensagem
    return details


class AvisoValidationRoute(APIRoute):
    """Envelope de erro padronizado com mensagens em português por campo."""

    def get_route_handler(self):
        original_route_handler = super().get_route_handler()

        @wraps(original_route_handler)
        async def custom_route_handler(request: Request):
            try:
                return await original_route_handler(request)
            except RequestValidationError as error:
                return _error_response(
                    422,
                    "REQUEST_VALIDATION_ERROR",
                    "Requisição inválida",
                    _detalhes_validacao_aviso(error.errors()),
                )
            except AvisoValidationError as error:
                return _error_response(
                    422,
                    "REQUEST_VALIDATION_ERROR",
                    "Requisição inválida",
                    [{"field": error.field, "message": str(error)}],
                )
            except AvisoNaoEncontradoError as error:
                return _error_response(404, "RESOURCE_NOT_FOUND", str(error))
            except HTTPException as error:
                code_by_status = {
                    400: "VALIDATION_ERROR",
                    401: "UNAUTHORIZED",
                    403: "FORBIDDEN",
                    404: "RESOURCE_NOT_FOUND",
                    409: "CONFLICT",
                    422: "REQUEST_VALIDATION_ERROR",
                    500: "INTERNAL_ERROR",
                }
                detail = error.detail
                message = str(detail) if detail else "Requisição inválida"
                return _error_response(
                    error.status_code,
                    code_by_status.get(error.status_code, "REQUEST_ERROR"),
                    message,
                )

        return custom_route_handler


router = APIRouter(
    prefix="/avisos",
    tags=["Avisos"],
    route_class=AvisoValidationRoute,
)


def get_repository(session: Annotated[Session, Depends(get_session)]):
    return AvisoRepository(session)


def get_use_case(repository: Annotated[AvisoRepository, Depends(get_repository)]):
    return GerenciarAvisosUseCase(repository)


@router.get("", response_model=list[AvisoResponseDTO])
async def listar_avisos(
    titulo: str | None = Query(default=None),
    busca: str | None = Query(default=None),
    use_case: GerenciarAvisosUseCase = Depends(get_use_case),
    _: dict = Depends(verify_any_user),
):
    termo_busca = titulo if titulo is not None else busca
    return use_case.listar(titulo=termo_busca)


@router.get("/notificacoes", response_model=list[NotificacaoAvisoResponseDTO])
async def listar_notificacoes_avisos(
    apos_id: int | None = Query(default=None, ge=0),
    limite: int = Query(default=10, ge=1, le=50),
    use_case: GerenciarAvisosUseCase = Depends(get_use_case),
    current_user: dict = Depends(verify_student_standard_access),
):
    """Notificações do aluno: só aluno aprovado com vínculo válido (decisão 6 do PO)."""
    return use_case.listar_notificacoes(
        aluno_id=int(current_user["current_user_id"]),
        apos_id=apos_id,
        limite=limite,
    )


@router.post(
    "/notificacoes/dispositivos",
    response_model=OperacaoDispositivoResponseDTO,
    status_code=status.HTTP_201_CREATED,
)
async def registrar_dispositivo(
    dados: RegistrarDispositivoDTO,
    session: Session = Depends(get_session),
    current_user: dict = Depends(verify_student_standard_access),
):
    """Registra o aparelho do aluno para receber notificações push (HU-024)."""
    dispositivo = NotificacaoPushService(session).registrar_dispositivo(
        usuario_id=int(current_user["current_user_id"]),
        token=dados.token,
        plataforma=dados.plataforma,
    )
    return {
        "message": "Aparelho registrado para receber notificações",
        "data": {
            "id": dispositivo.id,
            "plataforma": dispositivo.plataforma,
            "ativo": dispositivo.ativo,
        },
    }


@router.delete("/notificacoes/dispositivos", response_model=OperacaoDispositivoResponseDTO)
async def remover_dispositivo(
    dados: RemoverDispositivoDTO,
    session: Session = Depends(get_session),
    current_user: dict = Depends(require_roles("aluno")),
):
    """Tira o aparelho da lista de envio (ao sair da conta). É idempotente."""
    NotificacaoPushService(session).remover_dispositivo(
        usuario_id=int(current_user["current_user_id"]),
        token=dados.token,
    )
    return {"message": "Aparelho removido das notificações"}


@router.post(
    "",
    response_model=OperacaoAvisoResponseDTO,
    status_code=status.HTTP_201_CREATED,
)
async def publicar_aviso(
    dados: CriarAvisoDTO,
    background_tasks: BackgroundTasks,
    use_case: GerenciarAvisosUseCase = Depends(get_use_case),
    dispatcher: PushDispatcher = Depends(get_dispatcher),
    current_user: dict = Depends(require_roles(CargoEnum.ADMINISTRADOR.value)),
):
    resultado = use_case.criar(
        titulo=dados.titulo,
        descricao=dados.descricao,
        autor_id=int(current_user["current_user_id"]),
    )
    # O envio ao serviço de mensageria roda depois da resposta: a publicação não espera por ele
    # e uma falha dele não desfaz o aviso (o aluno ainda o vê no mural).
    background_tasks.add_task(dispatcher.enviar_do_aviso, resultado["id"])
    return {
        "message": "Aviso publicado com sucesso",
        "data": resultado,
    }


@router.patch("/{aviso_id}", response_model=OperacaoAvisoResponseDTO)
async def atualizar_aviso(
    aviso_id: int,
    dados: AtualizarAvisoDTO,
    use_case: GerenciarAvisosUseCase = Depends(get_use_case),
    current_user: dict = Depends(require_roles(CargoEnum.ADMINISTRADOR.value)),
):
    resultado = use_case.atualizar(
        aviso_id=aviso_id,
        usuario_id=int(current_user["current_user_id"]),
        titulo=dados.titulo,
        descricao=dados.descricao,
    )
    return {"message": "Aviso atualizado com sucesso", "data": resultado}


@router.delete("/{aviso_id}", response_model=OperacaoAvisoResponseDTO)
async def inativar_aviso(
    aviso_id: int,
    use_case: GerenciarAvisosUseCase = Depends(get_use_case),
    current_user: dict = Depends(require_roles(CargoEnum.ADMINISTRADOR.value)),
):
    """Soft delete: o aviso fica no banco como inativo e sai do mural."""
    resultado = use_case.inativar(
        aviso_id=aviso_id,
        usuario_id=int(current_user["current_user_id"]),
    )
    return {"message": "Aviso inativado com sucesso", "data": resultado}
