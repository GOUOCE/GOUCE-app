from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)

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
    # Dia da viagem, nas notificações de realocação (abre a Consulta de Alocação do dia).
    data_referencia = Column(Date, nullable=True)


class DispositivoPushORM(Base):
    """Aparelho do aluno registrado para receber notificações push (HU-024).

    O `token` é do serviço de mensageria (Expo Push, que entrega por FCM ou APNs) e pertence a
    um aparelho; se outra conta entrar no mesmo aparelho, o token passa para ela.
    """

    __tablename__ = "dispositivo_push"
    __table_args__ = (
        CheckConstraint("plataforma IN ('android', 'ios')", name="ck_dispositivo_push_plataforma"),
        UniqueConstraint("token", name="uq_dispositivo_push_token"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    usuario_id = Column(
        Integer,
        ForeignKey("usuario.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token = Column(String(255), nullable=False)
    plataforma = Column(String(20), nullable=False)
    ativo = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    data_criacao = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
    )
    data_atualizacao = Column(DateTime(timezone=True), nullable=True)


class NotificacaoEnvioORM(Base):
    """Registro de cada disparo ao serviço de mensageria (RNF-014).

    Guarda o evento, o aluno destinatário e o resultado; `SEM_DISPOSITIVO` marca o aluno
    elegível que ainda não registrou aparelho (ele vê o aviso ao abrir o mural).
    """

    __tablename__ = "notificacao_envio"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ENVIADO', 'FALHOU', 'SEM_DISPOSITIVO')",
            name="ck_notificacao_envio_status",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    notificacao_id = Column(
        Integer,
        ForeignKey("notificacao.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    usuario_id = Column(
        Integer,
        ForeignKey("usuario.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dispositivo_id = Column(
        Integer,
        ForeignKey("dispositivo_push.id", ondelete="SET NULL"),
        nullable=True,
    )
    status = Column(String(20), nullable=False)
    detalhe = Column(Text, nullable=True)
    data_envio = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
    )
