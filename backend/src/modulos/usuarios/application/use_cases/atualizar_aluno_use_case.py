from src.modulos.usuarios.application.dtos.usuario_dto import AtualizarAlunoDTO
from src.modulos.usuarios.infrastructure.repositories.usuario_repository import SQLAlchemyUsuarioRepository
from src.shared.validators.telefone_validator import TelefoneValidator


class AtualizarAlunoValidationError(ValueError):
    def __init__(self, field: str, message: str, status_code: int = 400):
        self.field = field
        self.status_code = status_code
        super().__init__(message)


class AtualizarAlunoUseCase:
    """
    Caso de uso responsável por atualizar dados parciais do aluno (como telefone e bairro).
    """

    def __init__(self, repository: SQLAlchemyUsuarioRepository):
        self.repository = repository
        self.telefone_validator = TelefoneValidator()

    def execute(self, user_id: int, dto: AtualizarAlunoDTO) -> AtualizarAlunoDTO:
        if not user_id or not isinstance(user_id, int) or user_id <= 0:
            raise ValueError("ID de usuário inválido")

        if dto.telefone is not None:
            if not self.telefone_validator.validar_telefone(dto.telefone):
                raise AtualizarAlunoValidationError(
                    "telefone",
                    "Telefone celular inválido. Informe um número celular válido com DDD (ex: 11987654321)",
                )

        bairro_id_val = None
        if dto.bairro_id is not None:
            bairro_id_val = self._validar_bairro(dto.bairro_id)

        usuario, aluno = self.repository.atualizar_dados_parciais(
            user_id=user_id,
            telefone=dto.telefone,
            bairro_id=bairro_id_val
        )

        if not usuario:
            raise ValueError(f"Usuário com ID {user_id} não encontrado")

        return AtualizarAlunoDTO(
            telefone=usuario.telefone,
            bairro_id=aluno.bairro_id if aluno else None
        )

    def _validar_bairro(self, valor) -> int:
        """O bairro é o id numérico de um bairro ativo; qualquer outro valor é recusado (issue #556)."""
        mensagem = "Bairro inválido. Selecione um bairro ativo da lista."
        if isinstance(valor, bool):
            raise AtualizarAlunoValidationError("bairro_id", mensagem, status_code=422)
        if isinstance(valor, str):
            texto = valor.strip()
            if not texto.isascii() or not texto.isdigit():
                raise AtualizarAlunoValidationError("bairro_id", mensagem, status_code=422)
            valor = int(texto)
        if not isinstance(valor, int) or valor <= 0:
            raise AtualizarAlunoValidationError("bairro_id", mensagem, status_code=422)
        if not self.repository.buscar_bairro_ativo(valor):
            raise AtualizarAlunoValidationError("bairro_id", mensagem, status_code=422)
        return valor
