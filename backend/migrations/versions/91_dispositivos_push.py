"""add dispositivo_push and notificacao_envio, and data_referencia in notificacao (HU-024)

Revision ID: 91_dispositivos_push
Revises: 90_avisos_situacao
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "91_dispositivos_push"
down_revision: Union[str, None] = "90_avisos_situacao"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Dia da viagem a que a notificação de realocação se refere (abre a Consulta de Alocação).
    op.add_column("notificacao", sa.Column("data_referencia", sa.Date(), nullable=True))

    op.create_table(
        "dispositivo_push",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "usuario_id",
            sa.Integer(),
            sa.ForeignKey("usuario.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token", sa.String(length=255), nullable=False),
        sa.Column("plataforma", sa.String(length=20), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "data_criacao",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("data_atualizacao", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "plataforma IN ('android', 'ios')", name="ck_dispositivo_push_plataforma"
        ),
        sa.UniqueConstraint("token", name="uq_dispositivo_push_token"),
    )
    op.create_index("ix_dispositivo_push_usuario_id", "dispositivo_push", ["usuario_id"])

    op.create_table(
        "notificacao_envio",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "notificacao_id",
            sa.Integer(),
            sa.ForeignKey("notificacao.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "usuario_id",
            sa.Integer(),
            sa.ForeignKey("usuario.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "dispositivo_id",
            sa.Integer(),
            sa.ForeignKey("dispositivo_push.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("detalhe", sa.Text(), nullable=True),
        sa.Column(
            "data_envio",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.CheckConstraint(
            "status IN ('ENVIADO', 'FALHOU', 'SEM_DISPOSITIVO')",
            name="ck_notificacao_envio_status",
        ),
    )
    op.create_index("ix_notificacao_envio_notificacao_id", "notificacao_envio", ["notificacao_id"])
    op.create_index("ix_notificacao_envio_usuario_id", "notificacao_envio", ["usuario_id"])


def downgrade() -> None:
    op.drop_index("ix_notificacao_envio_usuario_id", table_name="notificacao_envio")
    op.drop_index("ix_notificacao_envio_notificacao_id", table_name="notificacao_envio")
    op.drop_table("notificacao_envio")
    op.drop_index("ix_dispositivo_push_usuario_id", table_name="dispositivo_push")
    op.drop_table("dispositivo_push")
    op.drop_column("notificacao", "data_referencia")
