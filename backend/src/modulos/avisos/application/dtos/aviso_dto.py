import re
from datetime import date, datetime
from typing import Literal
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

TITULO_MIN, TITULO_MAX = 3, 150
DESCRICAO_MIN, DESCRICAO_MAX = 3, 2000


class CriarAvisoDTO(BaseModel):
    """Dados necessários para publicar um novo aviso no mural (HU-023)."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    titulo: str = Field(min_length=TITULO_MIN, max_length=TITULO_MAX)
    descricao: str = Field(
        min_length=DESCRICAO_MIN,
        max_length=DESCRICAO_MAX,
        validation_alias=AliasChoices("descricao", "conteudo"),
    )

    @field_validator("titulo", mode="before")
    @classmethod
    def normalizar_titulo(cls, value: object) -> object:
        if isinstance(value, str):
            return re.sub(r"\s+", " ", value.strip())
        return value

    @field_validator("descricao", mode="before")
    @classmethod
    def normalizar_descricao(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class AtualizarAvisoDTO(BaseModel):
    """Dados para editar um aviso publicado (HU-023, AC-04). Os campos enviados são trocados."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    titulo: str | None = Field(default=None, min_length=TITULO_MIN, max_length=TITULO_MAX)
    descricao: str | None = Field(
        default=None,
        min_length=DESCRICAO_MIN,
        max_length=DESCRICAO_MAX,
        validation_alias=AliasChoices("descricao", "conteudo"),
    )

    @field_validator("titulo", mode="before")
    @classmethod
    def normalizar_titulo(cls, value: object) -> object:
        if isinstance(value, str):
            return re.sub(r"\s+", " ", value.strip())
        return value

    @field_validator("descricao", mode="before")
    @classmethod
    def normalizar_descricao(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class AvisoResponseDTO(BaseModel):
    """Representação pública de um aviso publicado no mural."""

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
    )

    id: int
    titulo: str
    descricao: str
    conteudo: str
    autor_id: int
    data_criacao: datetime
    data_atualizacao: datetime | None = None
    ativo: bool = True


class OperacaoAvisoResponseDTO(BaseModel):
    """Envelope padrão de resposta para operações de escrita de avisos."""

    success: bool = True
    message: str
    data: AvisoResponseDTO | None = None


class NotificacaoAvisoResponseDTO(BaseModel):
    """Representação de uma notificação push de aviso ou realocação (HU-024)."""

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
    )

    id: int
    tipo: str
    app_nome: str
    titulo: str
    mensagem: str
    aviso_id: int | None = None
    data_referencia: date | None = None
    data_criacao: datetime


# Token do Expo Push (entrega por FCM ou APNs): ExponentPushToken[...] ou ExpoPushToken[...].
TOKEN_PUSH_PADRAO = r"^Expo(nent)?PushToken\[[^\[\]\s]{8,200}\]$"


class RegistrarDispositivoDTO(BaseModel):
    """Aparelho do aluno que passa a receber as notificações push (HU-024)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    token: str = Field(pattern=TOKEN_PUSH_PADRAO, max_length=255)
    plataforma: Literal["android", "ios"]


class RemoverDispositivoDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    token: str = Field(pattern=TOKEN_PUSH_PADRAO, max_length=255)


class DispositivoResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    plataforma: str
    ativo: bool


class OperacaoDispositivoResponseDTO(BaseModel):
    success: bool = True
    message: str
    data: DispositivoResponseDTO | None = None
