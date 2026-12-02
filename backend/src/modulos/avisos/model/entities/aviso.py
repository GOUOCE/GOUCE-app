from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, text

from src.shared.infrastructure.db import Base


class AvisoORM(Base):
    """Comunicado publicado por um administrador no Mural de Avisos (HU-023)."""

    __tablename__ = "aviso"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titulo = Column(String(150), nullable=False)
    descricao = Column(Text, nullable=False)
    autor_id = Column(
        Integer,
        ForeignKey("usuario.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    data_criacao = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
        index=True,
    )
    # Inativar é soft delete: o registro fica no banco e sai do mural (AC-05).
    ativo = Column(Boolean, nullable=False, default=True, server_default=text("true"), index=True)
    data_atualizacao = Column(DateTime(timezone=True), nullable=True)


class NotificacaoORM(Base):
    """Evento de notificação do aluno (HU-024), guardado no banco.

    `destinatario_id` nulo vale para todos os alunos elegíveis (aviso); preenchido, só para
    aquele aluno (realocação). O `id` cresce de forma única para os dois tipos, então um
    único cursor (`apos_id`) serve a ambos.
    """

    __tablename__ = "notificacao"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tipo = Column(String(20), nullable=False)
    aviso_id = Column(
        Integer,
        ForeignKey("aviso.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    destinatario_id = Column(
        Integer,
        ForeignKey("usuario.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    titulo = Column(String(150), nullable=False)
    mensagem = Column(Text, nullable=False)
    data_criacao = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
        index=True,
    )
