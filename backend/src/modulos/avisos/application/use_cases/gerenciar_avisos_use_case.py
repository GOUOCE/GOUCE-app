"""Casos de uso para o gerenciamento do Mural de Avisos (HU-023)."""

import re

from src.modulos.avisos.application.dtos.aviso_dto import (
    DESCRICAO_MAX,
    DESCRICAO_MIN,
    TITULO_MAX,
    TITULO_MIN,
)
from src.modulos.avisos.infrastructure.repositories.aviso_repository import (
    AvisoRepository,
)
from src.modulos.avisos.infrastructure.services.notificacao_push_service import (
    NotificacaoPushService,
)


class AvisoValidationError(ValueError):
    """Erro de validação de domínio/aplicação no gerenciamento de avisos."""

    def __init__(self, field: str, message: str):
        self.field = field
        super().__init__(message)


class AvisoNaoEncontradoError(LookupError):
    """O aviso não existe ou já foi inativado."""


class GerenciarAvisosUseCase:
    """Coordena validações de negócio e operações do repositório de avisos."""

    def __init__(
        self,
        repository: AvisoRepository,
        notificacao_service: NotificacaoPushService | None = None,
    ):
        self.repository = repository
        self.notificacao_service = notificacao_service or NotificacaoPushService(
            repository.session
        )

    def criar(self, titulo: str, descricao: str, autor_id: int) -> dict:
        self._validar_id(autor_id, "autor_id")
        titulo_validado = self._validar_titulo(titulo)
        descricao_validada = self._validar_descricao(descricao)
        aviso_criado = self.repository.criar(
            titulo=titulo_validado,
            descricao=descricao_validada,
            autor_id=autor_id,
        )
        return aviso_criado

    def atualizar(
        self,
        aviso_id: int,
        usuario_id: int,
        titulo: str | None = None,
        descricao: str | None = None,
    ) -> dict:
        self._validar_id(aviso_id, "aviso_id")
        self._validar_id(usuario_id, "usuario_id")
        if titulo is None and descricao is None:
            raise AvisoValidationError(
                "titulo", "Informe o título ou a descrição para atualizar o aviso."
            )
        titulo_validado = self._validar_titulo(titulo) if titulo is not None else None
        descricao_validada = (
            self._validar_descricao(descricao) if descricao is not None else None
        )
        atualizado = self.repository.atualizar(
            aviso_id=aviso_id,
            usuario_id=usuario_id,
            titulo=titulo_validado,
            descricao=descricao_validada,
        )
        if atualizado is None:
            raise AvisoNaoEncontradoError("Aviso não encontrado.")
        return atualizado

    def inativar(self, aviso_id: int, usuario_id: int) -> dict:
        self._validar_id(aviso_id, "aviso_id")
        self._validar_id(usuario_id, "usuario_id")
        inativado = self.repository.inativar(aviso_id=aviso_id, usuario_id=usuario_id)
        if inativado is None:
            raise AvisoNaoEncontradoError("Aviso não encontrado.")
        return inativado

    def listar(self, titulo: str | None = None) -> list[dict]:
        if titulo is not None:
            if not isinstance(titulo, str):
                raise AvisoValidationError(
                    "titulo",
                    "O filtro de título deve ser um texto válido.",
                )
            titulo = titulo.strip()

        return self.repository.listar(titulo=titulo)

    def listar_notificacoes(
        self,
        aluno_id: int,
        apos_id: int | None = None,
        limite: int = 10,
    ) -> list[dict]:
        self._validar_id(aluno_id, "aluno_id")
        if apos_id is not None:
            if isinstance(apos_id, bool) or not isinstance(apos_id, int) or apos_id < 0:
                raise AvisoValidationError(
                    "apos_id",
                    "O identificador de referência deve ser um número inteiro não negativo.",
                )
        return self.notificacao_service.listar_para_aluno(
            aluno_id=aluno_id,
            apos_id=apos_id,
            limite=limite,
        )

    @staticmethod
    def _validar_titulo(valor: str) -> str:
        if not isinstance(valor, str):
            raise AvisoValidationError(
                "titulo",
                "Título deve ser um texto válido.",
            )
        normalizado = re.sub(r"\s+", " ", valor.strip())
        if not normalizado:
            raise AvisoValidationError(
                "titulo",
                "Título é obrigatório.",
            )
        if len(normalizado) < TITULO_MIN:
            raise AvisoValidationError(
                "titulo",
                f"O título deve ter pelo menos {TITULO_MIN} caracteres.",
            )
        if len(normalizado) > TITULO_MAX:
            raise AvisoValidationError(
                "titulo",
                f"O título deve ter no máximo {TITULO_MAX} caracteres.",
            )
        return normalizado

    @staticmethod
    def _validar_descricao(valor: str) -> str:
        if not isinstance(valor, str):
            raise AvisoValidationError(
                "descricao",
                "Descrição deve ser um texto válido.",
            )
        normalizada = valor.strip()
        if not normalizada:
            raise AvisoValidationError(
                "descricao",
                "Descrição é obrigatória.",
            )
        if len(normalizada) < DESCRICAO_MIN:
            raise AvisoValidationError(
                "descricao",
                f"A descrição deve ter pelo menos {DESCRICAO_MIN} caracteres.",
            )
        if len(normalizada) > DESCRICAO_MAX:
            raise AvisoValidationError(
                "descricao",
                f"A descrição deve ter no máximo {DESCRICAO_MAX} caracteres.",
            )
        return normalizada

    @staticmethod
    def _validar_id(valor: int, campo: str) -> None:
        if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
            raise AvisoValidationError(
                campo,
                "ID deve ser um número inteiro positivo.",
            )
