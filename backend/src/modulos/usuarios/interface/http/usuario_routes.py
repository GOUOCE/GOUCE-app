import logging
import traceback
from functools import wraps
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File, Form
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import ValidationError
from sqlalchemy.orm import Session

from src.shared.infrastructure.db import get_session
from src.shared.http.validation import validation_message
from src.shared.validators.id_localidade_validator import IdLocalidade
from src.modulos.usuarios.application.use_cases.validar_vinculos_aluno_use_case import (
    ValidarVinculosAlunoUseCase,
    VinculoAlunoValidationError,
)
from src.shared.auth.dependencies import (
    require_roles,
    verify_student_profile_access,
    verify_student_standard_access,
)
from src.shared.auth.jwt_service import JWTService
from src.shared.security.argon2_hasher import Argon2PasswordHasher
from src.shared.enums.cargo_enum import CargoEnum
from src.shared.enums.status_cadastro_enum import StatusCadastroEnum
from src.shared.enums.tipo_documento_reenvio_enum import TipoDocumentoReenvioEnum
from src.shared.validators.senha_validator import SenhaValidator

from src.modulos.usuarios.application.dtos.usuario_dto import (
    CadastroUsuarioDTO,
    CadastroSucessoDTO,
    CadastroErrorResponseDTO,
    AtualizarStatusAlunoDTO,
    AprovacaoAlunoResponseDTO,
    AprovarAlunoResponseDTO,
    PerfilAlunoResponseDTO,
    RedefinirEmailDTO,
    UsuarioResponseDTO,
    UsuarioNomeEmailResponseDTO,
    AtualizarAlunoDTO,
)
from src.modulos.usuarios.application.use_cases.criar_usuario_use_case import (
    CadastroValidationError,
    ValidacaoMultiplaError,
    CriarUsuarioUseCase,
    EmailAlreadyRegisteredError,
)
from src.modulos.crud_basicos.infrastructure.repositories.bairro_repository import BairroRepository
from src.modulos.crud_basicos.infrastructure.repositories.faculdade_repository import FaculdadeRepository
from src.modulos.usuarios.application.use_cases.listar_usuarios_use_case import ListarUsuariosUseCase
from src.modulos.usuarios.application.use_cases.aprovar_aluno_use_case import (
    AprovarAlunoUseCase,
    AvaliacaoCadastroError,
    CadastroForaDaFilaError,
)
from src.modulos.usuarios.application.use_cases.obter_perfil_aluno_use_case import ObterPerfilAlunoUseCase
from src.modulos.usuarios.application.use_cases.redefinir_email_use_case import (
    RedefinirEmailUseCase,
    RedefinirEmailValidationError,
)
from src.modulos.usuarios.application.use_cases.atualizar_aluno_use_case import (
    AtualizarAlunoUseCase,
    AtualizarAlunoValidationError,
)
from src.modulos.usuarios.infrastructure.repositories.usuario_repository import (
    SQLAlchemyUsuarioRepository,
    CadastroDuplicadoError,
    EmailDuplicadoError,
)

from src.modulos.arquivos.infrastructure.repositories.arquivo_repository import SQLAlchemyArquivoRepository
from src.modulos.arquivos.infrastructure.services.minio_storage import MinioStorageService
from src.shared.infrastructure.services.email_service import SMTPEmailService
from src.modulos.arquivos.application.use_cases.salvar_arquivo_use_case import (
    ArquivoValidacaoError,
    SalvarArquivoUseCase,
)

logger = logging.getLogger(__name__)


def _validation_details(errors: list[dict]) -> list[dict]:
    details = []
    for error in errors:
        location = [
            str(part)
            for part in error.get("loc", ())
            if part not in {"body", "path", "query", "form"}
        ]
        details.append({
            "field": ".".join(location) or None,
            "message": validation_message(error, location[-1])
            if location and location[-1] in {"bairro_id", "faculdade_id"}
            else error.get("msg", "Valor inválido"),
        })
    return details


def _multiple_validation_details(error: ValidacaoMultiplaError) -> list[dict]:
    return [
        {
            "field": getattr(item, "field", None),
            "message": str(item),
        }
        for item in error.erros
    ]


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict] | None = None,
) -> JSONResponse:
    error = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": error},
    )


def _internal_error_response(error: Exception, context: str = "cadastro") -> JSONResponse:
    tb = traceback.format_exc()
    logger.error("Erro inesperado no %s: %s\n%s", context, error, tb)
    return _error_response(
        status_code=500,
        code="INTERNAL_ERROR",
        message="Erro interno ao processar a solicitação",
    )


class CadastroValidationRoute(APIRoute):
    """Padroniza apenas erros estruturais das rotas públicas de cadastro."""

    def get_route_handler(self):
        original_route_handler = super().get_route_handler()

        @wraps(original_route_handler)
        async def custom_route_handler(request: Request):
            try:
                return await original_route_handler(request)
            except RequestValidationError as error:
                return _error_response(
                    status_code=422,
                    code="REQUEST_VALIDATION_ERROR",
                    message="Requisição inválida",
                    details=_validation_details(error.errors()),
                )
            except HTTPException:
                raise
            except Exception as error:
                return _internal_error_response(error, context="cadastro")

        return custom_route_handler


class EdicaoPerfilValidationRoute(APIRoute):
    """Padroniza erros estruturais e internos das rotas de edição de perfil."""

    def get_route_handler(self):
        original_route_handler = super().get_route_handler()

        @wraps(original_route_handler)
        async def custom_route_handler(request: Request):
            try:
                return await original_route_handler(request)
            except RequestValidationError as error:
                return _error_response(
                    status_code=422,
                    code="REQUEST_VALIDATION_ERROR",
                    message="Requisição inválida",
                    details=_validation_details(error.errors()),
                )
            except HTTPException as error:
                if error.status_code >= 500:
                    return _internal_error_response(error, context="edicao-perfil")

                status_codes = {
                    400: "VALIDATION_ERROR",
                    401: "UNAUTHORIZED",
                    403: "FORBIDDEN",
                    404: "RESOURCE_NOT_FOUND",
                    409: "CONFLICT",
                    422: "REQUEST_VALIDATION_ERROR",
                }
                detail = error.detail
                if isinstance(detail, dict):
                    message = detail.get("message") or "Requisição inválida"
                    details = detail.get("details")
                else:
                    message = str(detail) if detail else "Requisição inválida"
                    details = None
                return _error_response(
                    status_code=error.status_code,
                    code=status_codes.get(error.status_code, "REQUEST_ERROR"),
                    message="Não autorizado" if error.status_code == 401 else message,
                    details=details,
                )
            except Exception as error:
                return _internal_error_response(error, context="edicao-perfil")

        return custom_route_handler


_ROTULOS_AVALIACAO = {
    "status_cadastro": "O status do cadastro",
    "motivo_reprovacao": "O motivo da reprovação",
    "documentos_reenvio": "Os documentos para reenvio",
    "tipo": "O tipo do documento",
    "motivo": "O motivo do documento",
    "aluno_id": "O ID do aluno",
}


def _opcoes(enum_cls) -> str:
    valores = [item.value for item in enum_cls]
    return f"{', '.join(valores[:-1])} ou {valores[-1]}"


def _mensagem_validacao_avaliacao(error: dict, campo: str | None) -> str:
    """Traduz as recusas estruturais da avaliação de cadastro para mensagens em português."""
    tipo = error.get("type")
    contexto = error.get("ctx") or {}
    rotulo = _ROTULOS_AVALIACAO.get(campo, "O valor informado")

    if tipo == "value_error":
        return str(error.get("msg", "")).removeprefix("Value error, ") or "Valor inválido."
    if tipo == "missing":
        return f"{rotulo} é obrigatório."
    if tipo == "string_too_short":
        return {
            "motivo": "Informe o motivo do documento.",
            "motivo_reprovacao": "Informe o motivo da reprovação.",
        }.get(campo, f"{rotulo} é curto demais.")
    if tipo == "string_too_long":
        return f"{rotulo} deve ter no máximo {contexto.get('max_length')} caracteres."
    if tipo == "enum" and campo == "tipo":
        return f"Tipo de documento inválido. Use {_opcoes(TipoDocumentoReenvioEnum)}."
    if tipo == "enum" and campo == "status_cadastro":
        return f"Status do cadastro inválido. Use {_opcoes(StatusCadastroEnum)}."
    if tipo in {"int_parsing", "int_type", "int_from_float"}:
        return f"{rotulo} deve ser um número inteiro."
    if tipo == "string_type":
        return f"{rotulo} deve ser um texto."
    if tipo == "list_type":
        return f"{rotulo} devem ser enviados em uma lista."
    if tipo in {"json_invalid", "model_attributes_type", "dict_type"}:
        return "Corpo da requisição inválido. Envie um JSON válido."
    return f"{rotulo} é inválido."


def _avaliacao_validation_details(errors: list[dict]) -> list[dict]:
    details = []
    for error in errors:
        partes = [
            str(parte)
            for parte in error.get("loc", ())
            if parte not in {"body", "path", "query", "form"}
        ]
        # JSON malformado aponta a posição do caractere, não um campo.
        if error.get("type") == "json_invalid":
            partes = []
        campo = next((parte for parte in reversed(partes) if not parte.isdigit()), None)
        details.append({
            "field": ".".join(partes) or None,
            "message": _mensagem_validacao_avaliacao(error, campo),
        })
    return details


class AvaliacaoCadastroValidationRoute(APIRoute):
    """Traduz e padroniza as recusas estruturais das rotas de avaliação de cadastro (HU-027)."""

    def get_route_handler(self):
        original_route_handler = super().get_route_handler()

        @wraps(original_route_handler)
        async def custom_route_handler(request: Request):
            try:
                return await original_route_handler(request)
            except RequestValidationError as error:
                return _error_response(
                    status_code=422,
                    code="REQUEST_VALIDATION_ERROR",
                    message="Requisição inválida",
                    details=_avaliacao_validation_details(error.errors()),
                )

        return custom_route_handler


CADASTRO_ERROR_RESPONSES = {
    400: {"model": CadastroErrorResponseDTO},
    409: {"model": CadastroErrorResponseDTO},
    422: {"model": CadastroErrorResponseDTO},
    500: {"model": CadastroErrorResponseDTO},
}


router = APIRouter(prefix="/usuarios", tags=["Usuários e Alunos"])
cadastro_router = APIRouter(route_class=CadastroValidationRoute)
edicao_router = APIRouter(route_class=EdicaoPerfilValidationRoute)
avaliacao_router = APIRouter(route_class=AvaliacaoCadastroValidationRoute)

EDICAO_ERROR_RESPONSES = {
    400: {"model": CadastroErrorResponseDTO},
    401: {"model": CadastroErrorResponseDTO},
    403: {"model": CadastroErrorResponseDTO},
    404: {"model": CadastroErrorResponseDTO},
    409: {"model": CadastroErrorResponseDTO},
    422: {"model": CadastroErrorResponseDTO},
    500: {"model": CadastroErrorResponseDTO},
}


def get_repository(session: Annotated[Session, Depends(get_session)]):
    return SQLAlchemyUsuarioRepository(session)


def get_arquivo_repository(session: Annotated[Session, Depends(get_session)]):
    return SQLAlchemyArquivoRepository(session)


def get_hasher():
    return Argon2PasswordHasher()


def get_token_service():
    return JWTService()


def get_storage_service():
    return MinioStorageService()


def get_bairro_repository(session: Annotated[Session, Depends(get_session)]) -> BairroRepository:
    return BairroRepository(session)


def get_faculdade_repository(session: Annotated[Session, Depends(get_session)]) -> FaculdadeRepository:
    return FaculdadeRepository(session)


def get_email_service():
    return SMTPEmailService()


@router.get(
    "/",
    response_model=list[dict],
    summary="Listar Todos os Usuários e Alunos",
)
async def listar_usuarios(
    status: str | None = Query(default=None, description="Filtrar por status do cadastro"),
    ordem: str | None = Query(default=None, description="asc|desc para ordenar por data de envio para análise"),
    repository=Depends(get_repository),
    current_user: Annotated[dict, Depends(require_roles(CargoEnum.ADMINISTRADOR.value))] = None,
):
    try:
        use_case = ListarUsuariosUseCase(repository)
        return use_case.execute(status=status, ordem=ordem)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Erro interno ao listar os usuários e alunos")


@router.get(
    "/alunos",
    response_model=list[dict],
    summary="Listar Todos os Alunos",
)
async def listar_alunos(
    status: str | None = Query(default=None, description="Filtrar por status do cadastro"),
    ordem: str | None = Query(default=None, description="asc|desc para ordenar por data de envio para análise"),
    repository=Depends(get_repository),
    current_user: Annotated[dict, Depends(require_roles(CargoEnum.ADMINISTRADOR.value))] = None,
):
    try:
        return repository.listar_alunos_resumo(status=status, ordem=ordem)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Erro interno ao listar os alunos")


@router.get(
    "/nomes-e-emails",
    response_model=list[UsuarioNomeEmailResponseDTO],
    summary="Listar Nome e E-mail dos Usuários",
)
async def listar_nomes_e_emails(
    roles: list[str] | None = Query(default=None),
    repository=Depends(get_repository),
    current_user: Annotated[dict, Depends(require_roles(CargoEnum.ADMINISTRADOR.value))] = None,
):
    return repository.listar_nomes_e_emails_por_roles(roles)


@cadastro_router.post(
    "/cadastrar",
    response_model=CadastroSucessoDTO,
    status_code=201,
    responses=CADASTRO_ERROR_RESPONSES,
    summary="Cadastrar Usuário / Aluno com Arquivos",
)
async def cadastrar_usuario_com_arquivos(
    nome: str = Form(...),
    email: str = Form(...),
    senha: str = Form(...),
    faculdade_id: Annotated[IdLocalidade, Form()] = ...,
    curso: str = Form(...),
    data_nascimento: str = Form(...),
    termos_de_uso: bool = Form(...),
    comprovante_matricula: UploadFile = File(..., description="Arquivo PDF ou Imagem do comprovante de matrícula"),
    comprovante_residencia: UploadFile = File(..., description="Arquivo PDF ou Imagem do comprovante de residência"),
    telefone: str = Form(...),
    bairro_id: Annotated[IdLocalidade, Form()] = ...,
    identificacao_genero: str = Form(...),
    tem_filhos: bool = Form(...),
    transgenero: str = Form(...),
    semestre_atual: Optional[int] = Form(None),
    periodo_ingresso: Optional[str] = Form(None),
    turno_curso: Optional[str] = Form(None),
    raca: str = Form(...),
    identificacao_sexual: str = Form(None),
    foto_perfil: UploadFile | str | None = File(None, description="Foto de perfil do aluno"),
    repository=Depends(get_repository),
    arquivo_repository=Depends(get_arquivo_repository),
    hasher=Depends(get_hasher),
    token_service=Depends(get_token_service),
    storage_service=Depends(get_storage_service),
    repository_faculdade: Annotated[FaculdadeRepository, Depends(get_faculdade_repository)] = None,
    repository_bairro: Annotated[BairroRepository, Depends(get_bairro_repository)] = None,
):
    cadastro_concluido = False
    salvar_arquivo_uc = None
    try:
        senha_valida, mensagem_senha = SenhaValidator().validar_senha(senha)
        if not senha_valida:
            return _error_response(
                status_code=400,
                code="VALIDATION_ERROR",
                message="Dados inválidos",
                details=[{"field": "senha", "message": mensagem_senha}],
            )

        ValidarVinculosAlunoUseCase(repository).execute(bairro_id, faculdade_id)
        salvar_arquivo_uc = SalvarArquivoUseCase(arquivo_repository, storage_service)

        # Normaliza campos opcionais para evitar strings vazias vindas do Swagger/FormData.
        telefone = telefone.strip() if isinstance(telefone, str) and telefone.strip() else None
        identificacao_genero = identificacao_genero.strip() if isinstance(identificacao_genero, str) and identificacao_genero.strip() else None
        raca = raca.strip() if isinstance(raca, str) and raca.strip() else None
        identificacao_sexual = identificacao_sexual.strip() if isinstance(identificacao_sexual, str) and identificacao_sexual.strip() else None
        periodo_ingresso = periodo_ingresso.strip() if isinstance(periodo_ingresso, str) and periodo_ingresso.strip() else None
        turno_curso = turno_curso.strip() if isinstance(turno_curso, str) and turno_curso.strip() else None

        # 1. Upload do comprovante de matrícula
        conteudo_mat = await comprovante_matricula.read()
        res_mat = salvar_arquivo_uc.execute(
            conteudo_mat,
            comprovante_matricula.filename or "comprovante_matricula",
            comprovante_matricula.content_type,
        )

        # 2. Upload do comprovante de residência
        conteudo_res = await comprovante_residencia.read()
        res_res = salvar_arquivo_uc.execute(
            conteudo_res,
            comprovante_residencia.filename or "comprovante_residencia",
            comprovante_residencia.content_type,
        )

        # 3. Upload da foto de perfil (se fornecida)
        foto_id = None
        if foto_perfil is not None and getattr(foto_perfil, "filename", None):
            conteudo_foto = await foto_perfil.read()
            res_foto = salvar_arquivo_uc.execute(
                conteudo_foto,
                foto_perfil.filename or "foto_perfil",
                foto_perfil.content_type,
            )
            foto_id = res_foto.id

        # 4. Montar DTO e Criar Aluno
        try:
            dto = CadastroUsuarioDTO(
                nome=nome,
                email=email,
                senha=senha,
                telefone=telefone,
                status_cadastro=StatusCadastroEnum.PENDENTE,
                faculdade_id=faculdade_id,
                bairro_id=bairro_id,
                id_comprovante_matricula=res_mat.id,
                id_comprovante_residencia=res_res.id,
                data_nascimento=data_nascimento,
                identificacao_genero=identificacao_genero,
                tem_filhos=tem_filhos,
                curso=curso,
                semestre_atual=semestre_atual,
                periodo_ingresso=periodo_ingresso,
                turno_curso=turno_curso,
                raca=raca,
                transgenero=transgenero,
                identificacao_sexual=identificacao_sexual,
                id_foto_aluno=foto_id,
                termos_de_uso=termos_de_uso,
            )
        except ValidationError as error:
            return _error_response(
                status_code=422,
                code="REQUEST_VALIDATION_ERROR",
                message="Requisição inválida",
                details=_validation_details(error.errors()),
            )

        use_case = CriarUsuarioUseCase(repository, hasher, token_service, repository_faculdade=repository_faculdade, repository_bairro=repository_bairro, arquivo_repository=arquivo_repository)
        resposta = use_case.execute(dto)
        cadastro_concluido = True
        return resposta
    except VinculoAlunoValidationError as error:
        return _error_response(
            status_code=422,
            code="REQUEST_VALIDATION_ERROR",
            message="Requisição inválida",
            details=[{"field": error.field, "message": str(error)}],
        )
    except EmailAlreadyRegisteredError:
        return _error_response(
            status_code=409,
            code="EMAIL_ALREADY_REGISTERED",
            message="E-mail já cadastrado no sistema",
        )
    except ValidacaoMultiplaError as error:
        return _error_response(
            status_code=400,
            code="VALIDATION_ERROR",
            message="Dados inválidos",
            details=_multiple_validation_details(error),
        )
    except ArquivoValidacaoError as error:
        return _error_response(
            status_code=400,
            code="VALIDATION_ERROR",
            message="Dados inválidos",
            details=[{"field": "arquivo", "message": str(error)}],
        )
    except EmailDuplicadoError:
        return _error_response(
            status_code=409,
            code="EMAIL_ALREADY_REGISTERED",
            message="E-mail já cadastrado no sistema",
        )
    except CadastroDuplicadoError:
        return _error_response(
            status_code=409,
            code="REGISTRATION_CONFLICT",
            message="Não foi possível concluir o cadastro devido a dados já existentes",
        )
    except CadastroValidationError as error:
        return _error_response(
            status_code=400,
            code="VALIDATION_ERROR",
            message="Dados inválidos",
            details=[{"field": error.field, "message": str(error)}],
        )
    except HTTPException:
        raise
    except ValueError as error:
        return _internal_error_response(error, context="cadastro")
    except Exception as error:
        return _internal_error_response(error, context="cadastro")
    finally:
        if salvar_arquivo_uc is not None and not cadastro_concluido:
            salvar_arquivo_uc.limpar_arquivos_criados()


@cadastro_router.post(
    "/cadastrar-json",
    response_model=CadastroSucessoDTO,
    status_code=201,
    responses=CADASTRO_ERROR_RESPONSES,
    summary="Cadastrar Usuário via JSON",
)
async def cadastrar_usuario_json(
    data: CadastroUsuarioDTO,
    repository=Depends(get_repository),
    arquivo_repository=Depends(get_arquivo_repository),
    hasher=Depends(get_hasher),
    token_service=Depends(get_token_service),
    repository_faculdade: Annotated[FaculdadeRepository, Depends(get_faculdade_repository)] = None,
    repository_bairro: Annotated[BairroRepository, Depends(get_bairro_repository)] = None,
):
    try:
        use_case = CriarUsuarioUseCase(repository, hasher, token_service, repository_faculdade=repository_faculdade, repository_bairro=repository_bairro, arquivo_repository=arquivo_repository)
        return use_case.execute(data)
    except VinculoAlunoValidationError as error:
        return _error_response(
            status_code=422,
            code="REQUEST_VALIDATION_ERROR",
            message="Requisição inválida",
            details=[{"field": error.field, "message": str(error)}],
        )
    except EmailAlreadyRegisteredError:
        return _error_response(
            status_code=409,
            code="EMAIL_ALREADY_REGISTERED",
            message="E-mail já cadastrado no sistema",
        )
    except ValidacaoMultiplaError as error:
        return _error_response(
            status_code=400,
            code="VALIDATION_ERROR",
            message="Dados inválidos",
            details=_multiple_validation_details(error),
        )
    except ArquivoValidacaoError as error:
        return _error_response(
            status_code=400,
            code="VALIDATION_ERROR",
            message="Dados inválidos",
            details=[{"field": "arquivo", "message": str(error)}],
        )
    except EmailDuplicadoError:
        return _error_response(
            status_code=409,
            code="EMAIL_ALREADY_REGISTERED",
            message="E-mail já cadastrado no sistema",
        )
    except CadastroDuplicadoError:
        return _error_response(
            status_code=409,
            code="REGISTRATION_CONFLICT",
            message="Não foi possível concluir o cadastro devido a dados já existentes",
        )
    except CadastroValidationError as error:
        return _error_response(
            status_code=400,
            code="VALIDATION_ERROR",
            message="Dados inválidos",
            details=[{"field": error.field, "message": str(error)}],
        )
    except HTTPException:
        raise
    except ValueError as error:
        return _internal_error_response(error, context="cadastro-json")
    except Exception as error:
        return _internal_error_response(error, context="cadastro-json")


# Aliases para retrocompatibilidade
@cadastro_router.post(
    "/cadastro",
    response_model=CadastroSucessoDTO,
    status_code=201,
    responses=CADASTRO_ERROR_RESPONSES,
    include_in_schema=False,
)
@cadastro_router.post(
    "/register",
    response_model=CadastroSucessoDTO,
    status_code=201,
    responses=CADASTRO_ERROR_RESPONSES,
    include_in_schema=False,
)
async def cadastrar_usuario_alias(
    data: CadastroUsuarioDTO,
    repository=Depends(get_repository),
    arquivo_repository=Depends(get_arquivo_repository),
    hasher=Depends(get_hasher),
    token_service=Depends(get_token_service),
):
    return await cadastrar_usuario_json(data, repository, arquivo_repository, hasher, token_service)


@avaliacao_router.patch(
    "/alunos/{aluno_id}/aprovar",
    response_model=AprovarAlunoResponseDTO,
)
async def aprovar_aluno(
    aluno_id: int,
    repository=Depends(get_repository),
    current_user: Annotated[
        dict,
        Depends(require_roles(CargoEnum.ADMINISTRADOR.value)),
    ] = None,
):
    try:
        use_case = AprovarAlunoUseCase(repository)

        resultado = use_case.execute(
            aluno_id=aluno_id,
            novo_status=StatusCadastroEnum.ATIVADO,
            usuario_responsavel_id=current_user.get("current_user_id"),
        )

        usuario, aluno = repository.buscar_com_detalhes_por_id(aluno_id)

        if usuario and getattr(usuario, "email", None):
            email_service = get_email_service()

            enviado = email_service.enviar_aprovacao_aluno(
                email_destino=usuario.email,
                nome_usuario=usuario.nome_completo,
            )

            if not enviado:
                logger.warning(
                    "E-mail de aprovação não enviado para o aluno %s",
                    aluno_id,
                )

        return resultado

    except HTTPException:
        raise

    except CadastroForaDaFilaError as error:
        raise HTTPException(status_code=409, detail=str(error))

    except AvaliacaoCadastroError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except ValueError as error:
        if "não encontrado" in str(error).lower():
            raise HTTPException(
                status_code=404,
                detail="Aluno não encontrado",
            )
        raise HTTPException(
            status_code=400,
            detail="Dados inválidos",
        )

    except Exception:
        logger.exception(
            "Erro interno ao aprovar o cadastro do aluno %s",
            aluno_id,
        )
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao aprovar o cadastro do aluno",
        )



@avaliacao_router.patch(
    "/alunos/{aluno_id}/status",
    response_model=AprovacaoAlunoResponseDTO,
    summary="Atualizar status e solicitar reenvio de documentos",
    description=(
        "Use status_cadastro=rejeitado para rejeitar o cadastro. "
        "Nesse caso, informe documentos_reenvio como uma lista contendo "
        "tipo e motivo para cada documento que o aluno deverá reenviar. "
        "Os tipos aceitos são comprovante_matricula, comprovante_residencia "
        "e foto_perfil."
    ),
)
async def atualizar_status_aluno(
    aluno_id: int,
    data: AtualizarStatusAlunoDTO,
    repository=Depends(get_repository),
    current_user: Annotated[
        dict,
        Depends(require_roles(CargoEnum.ADMINISTRADOR.value)),
    ] = None,
):
    try:
        use_case = AprovarAlunoUseCase(repository)

        resultado = use_case.execute(
            aluno_id=aluno_id,
            novo_status=data.status_cadastro,
            motivo_reprovacao=data.motivo_reprovacao,
            documentos_reenvio=getattr(data, "documentos_reenvio", None),
            usuario_responsavel_id=current_user.get("current_user_id"),
        )

        if data.status_cadastro == StatusCadastroEnum.REJEITADO:
            usuario, aluno = repository.buscar_com_detalhes_por_id(aluno_id)

            if usuario and aluno and getattr(usuario, "email", None):
                email_service = get_email_service()

                enviado = email_service.enviar_documentos_rejeitados(
                    email_destino=usuario.email,
                    nome_usuario=usuario.nome_completo,
                    documentos=repository.normalizar_documentos_reenvio(
                        getattr(aluno, "documentos_reenvio", None)
                    ) or [],
                )

                if not enviado:
                    logger.warning(
                        "E-mail de rejeição não enviado para o aluno %s",
                        aluno_id,
                    )

        elif data.status_cadastro == StatusCadastroEnum.ATIVADO:
            usuario, aluno = repository.buscar_com_detalhes_por_id(aluno_id)

            if usuario and getattr(usuario, "email", None):
                email_service = get_email_service()

                enviado = email_service.enviar_aprovacao_aluno(
                    email_destino=usuario.email,
                    nome_usuario=usuario.nome_completo,
                )

                if not enviado:
                    logger.warning(
                        "E-mail de aprovação não enviado para o aluno %s",
                        aluno_id,
                    )

        return resultado

    except HTTPException:
        raise

    except CadastroForaDaFilaError as error:
        raise HTTPException(status_code=409, detail=str(error))

    except AvaliacaoCadastroError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except ValueError as error:
        if "não encontrado" in str(error).lower():
            raise HTTPException(
                status_code=404,
                detail="Aluno não encontrado",
            )
        raise HTTPException(
            status_code=400,
            detail="Dados inválidos",
        )

    except Exception:
        logger.exception(
            "Erro interno ao atualizar o status do aluno %s",
            aluno_id,
        )
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao atualizar o status do aluno",
        )


@router.get(
    "/verificar-email/{email:path}",
)
async def verificar_email(
    email: str,
    repository=Depends(get_repository),
):
    try:
        usuario = repository.buscar_por_email(email.lower().strip())
        return {"existe": usuario is not None}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Erro interno ao verificar o e-mail")


@edicao_router.get(
    "/me",
    response_model=PerfilAlunoResponseDTO,
    responses=EDICAO_ERROR_RESPONSES,
)
async def obter_meu_perfil(
    # O aluno com vínculo vencido (HU-028) ou com cadastro pendente (HU-031)
    # precisa ver o perfil e o status.
    current_user: Annotated[dict, Depends(verify_student_profile_access)],
    repository=Depends(get_repository),
    arquivo_repository=Depends(get_arquivo_repository),
):
    try:
        user_id = current_user.get("current_user_id")
        if not isinstance(user_id, int) or isinstance(user_id, bool):
            raise HTTPException(status_code=401, detail="Sessão inválida")

        use_case = ObterPerfilAlunoUseCase(repository, arquivo_repository)
        perfil = use_case.execute(user_id)
        return perfil.model_copy(update={"acesso_expirado": bool(current_user.get("access_expired"))})
    except HTTPException:
        raise
    except ValidationError:
        # Dado gravado que não cabe no contrato de saída não é erro de regra de negócio (issue #555).
        logger.exception("Falha ao montar a resposta do perfil do aluno")
        raise HTTPException(status_code=500, detail="Erro interno ao consultar o perfil")
    except ValueError as error:
        if "não encontrado" in str(error).lower():
            raise HTTPException(status_code=404, detail="Usuário não encontrado")
        raise HTTPException(status_code=400, detail="Dados inválidos")
    except Exception:
        raise HTTPException(status_code=500, detail="Erro interno ao consultar o perfil")


@edicao_router.get(
    "/reenvio_documento",
    summary="Consultar documentos pendentes de reenvio",
)
async def consultar_reenvio_documento(
    current_user: Annotated[dict, Depends(require_roles(CargoEnum.ALUNO.value))],
    repository=Depends(get_repository),
):
    user_id = current_user.get("current_user_id")
    if not isinstance(user_id, int) or isinstance(user_id, bool):
        raise HTTPException(status_code=401, detail="Sessão inválida")

    _, aluno = repository.buscar_com_detalhes_por_id(user_id)
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")

    # Só o cadastro rejeitado tem pendência; depois do reenvio (pendente) os
    # motivos antigos não voltam como pendência (HU-031, AC-08).
    if current_user.get("current_status") != StatusCadastroEnum.REJEITADO.value:
        return {"documentos": []}

    documentos = repository.normalizar_documentos_reenvio(getattr(aluno, "documentos_reenvio", None)) or []
    return {"documentos": documentos}


@edicao_router.put(
    "/reenvio_documento",
    summary="Reenviar documentos depois de rejeição",
)
@edicao_router.patch(
    "/reenvio_documento",
    summary="Reenviar documentos depois de rejeição",
)
async def reenviar_documentos(
    current_user: Annotated[dict, Depends(require_roles(CargoEnum.ALUNO.value))],
    comprovante_matricula: UploadFile | str | None = File(
        default=None,
        description="Novo comprovante de matrícula",
    ),
    comprovante_residencia: UploadFile | str | None = File(
        default=None,
        description="Novo comprovante de residência",
    ),
    foto_perfil: UploadFile | str | None = File(
        default=None,
        description="Nova foto de perfil",
    ),
    repository=Depends(get_repository),
    arquivo_repository=Depends(get_arquivo_repository),
    storage_service=Depends(get_storage_service),
):
    user_id = current_user.get("current_user_id")
    if not isinstance(user_id, int) or isinstance(user_id, bool):
        raise HTTPException(status_code=401, detail="Sessão inválida")
    if current_user.get("current_status") != StatusCadastroEnum.REJEITADO.value:
        raise HTTPException(
            status_code=403,
            detail="O reenvio de documentos está disponível somente para cadastros rejeitados.",
        )

    aluno = repository.buscar_aluno_por_id(user_id)
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")

    documentos_reenvio = repository.normalizar_documentos_reenvio(
        getattr(aluno, "documentos_reenvio", None)
    ) or []
    arquivos = {
        "comprovante_matricula": comprovante_matricula,
        "comprovante_residencia": comprovante_residencia,
        "foto_perfil": foto_perfil,
    }
    arquivos_enviados = {
        tipo: arquivo
        for tipo, arquivo in arquivos.items()
        if getattr(arquivo, "filename", None) and callable(getattr(arquivo, "read", None))
    }
    if not arquivos_enviados:
        raise HTTPException(
            status_code=400,
            detail="Selecione pelo menos um documento para continuar o reenvio.",
        )

    tipos_permitidos = {tipo.value for tipo in TipoDocumentoReenvioEnum}
    tipos_solicitados = {documento["tipo"] for documento in documentos_reenvio}
    tipos_invalidos = tipos_solicitados - tipos_permitidos
    if tipos_invalidos:
        raise HTTPException(
            status_code=400,
            detail=(
                "Não foi possível processar a solicitação porque há tipos de documento inválidos: "
                + ", ".join(sorted(tipos_invalidos))
            ),
        )

    tipos_enviados = set(arquivos_enviados)
    nao_solicitados = tipos_enviados - tipos_solicitados
    faltantes = tipos_solicitados - tipos_enviados
    if nao_solicitados:
        raise HTTPException(
            status_code=400,
            detail=(
                "Este documento não foi solicitado pelo administrador: "
                + ", ".join(sorted(nao_solicitados))
            ),
        )
    if faltantes:
        raise HTTPException(
            status_code=400,
            detail=(
                "Para concluir o reenvio, envie também os seguintes documentos: "
                + ", ".join(sorted(faltantes))
            ),
        )

    salvar_arquivo_uc = SalvarArquivoUseCase(arquivo_repository, storage_service)
    ids_documentos = {}
    try:
        for tipo, arquivo in arquivos_enviados.items():
            resultado = salvar_arquivo_uc.execute(
                await arquivo.read(),
                arquivo.filename or tipo,
                arquivo.content_type,
            )
            ids_documentos[tipo] = resultado.id
    except ArquivoValidacaoError as error:
        raise HTTPException(
            status_code=400,
            detail=f"Não foi possível enviar o documento. {error}",
        )

    aluno_atualizado = repository.atualizar_documentos_reenvio(
        aluno_id=user_id,
        documentos_reenvio=documentos_reenvio,
        ids_documentos=ids_documentos,
    )

    return {
        "mensagem": "Documentos enviados com sucesso! Seu cadastro foi encaminhado para análise.",
        "status": aluno_atualizado.status_cadastro,
        "documentos_reenvio": repository.normalizar_documentos_reenvio(aluno_atualizado.documentos_reenvio) or [],
    }


@edicao_router.patch(
    "/me/email",
    response_model=UsuarioResponseDTO,
    responses=EDICAO_ERROR_RESPONSES,
    summary="Redefinir E-mail do Aluno Autenticado",
    description="Permite alterar o e-mail da conta se a senha atual for fornecida e estiver correta."
)
async def atualizar_email_autenticado(
    data: RedefinirEmailDTO,
    current_user: Annotated[dict, Depends(verify_student_standard_access)],
    repository=Depends(get_repository),
    hasher=Depends(get_hasher),
):
    try:
        user_id = current_user.get("current_user_id")
        if not isinstance(user_id, int) or isinstance(user_id, bool):
            raise HTTPException(status_code=401, detail="Sessão inválida")

        use_case = RedefinirEmailUseCase(repository, hasher)
        return use_case.execute(user_id, data)
    except RedefinirEmailValidationError as error:
        if error.code == "VALIDATION_ERROR":
            return _error_response(
                status_code=error.status_code,
                code=error.code,
                message="Dados inválidos",
                details=[{"field": error.field, "message": str(error)}],
            )
        return _error_response(
            status_code=error.status_code,
            code=error.code,
            message=str(error),
        )
    except ValueError as error:
        if "não encontrado" in str(error).lower():
            return _error_response(
                status_code=404,
                code="RESOURCE_NOT_FOUND",
                message="Usuário não encontrado",
            )
        return _error_response(
            status_code=400,
            code="VALIDATION_ERROR",
            message="Dados inválidos",
        )
    except HTTPException:
        raise
    except Exception as error:
        return _internal_error_response(error, context="edicao-email")


@edicao_router.patch(
    "/me",
    response_model=AtualizarAlunoDTO,
    responses=EDICAO_ERROR_RESPONSES,
    summary="Atualizar Perfil do Aluno",
    description="Permite que o aluno autenticado atualize parcialmente seus dados (bairro e telefone)."
)
async def atualizar_meu_perfil(
    data: AtualizarAlunoDTO,
    current_user: Annotated[dict, Depends(verify_student_standard_access)],
    repository=Depends(get_repository),
):
    try:
        user_id = current_user.get("current_user_id")
        if not isinstance(user_id, int) or isinstance(user_id, bool):
            raise HTTPException(status_code=401, detail="Sessão inválida")

        use_case = AtualizarAlunoUseCase(repository)
        return use_case.execute(user_id, data)
    except AtualizarAlunoValidationError as error:
        return _error_response(
            status_code=getattr(error, "status_code", 400),
            code="VALIDATION_ERROR",
            message="Dados inválidos",
            details=[{"field": error.field, "message": str(error)}],
        )
    except ValueError as error:
        if "não encontrado" in str(error).lower():
            return _error_response(
                status_code=404,
                code="RESOURCE_NOT_FOUND",
                message="Usuário não encontrado",
            )
        return _error_response(
            status_code=400,
            code="VALIDATION_ERROR",
            message="Dados inválidos",
        )
    except HTTPException:
        raise
    except Exception as error:
        return _internal_error_response(error, context="edicao-perfil")

router.include_router(cadastro_router)
router.include_router(edicao_router)
router.include_router(avaliacao_router)
