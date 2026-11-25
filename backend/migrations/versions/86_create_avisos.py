"""create aviso and notificacao tables for mural de avisos (HU-023) and notificacoes (HU-024)

Revision ID: 86_create_avisos
Revises: 85_repair_orm_timestamp_columns
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "86_create_avisos"
down_revision: Union[str, None] = "85_repair_orm_timestamp_columns"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "aviso",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("titulo", sa.String(length=150), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column(
            "autor_id",
            sa.Integer(),
            sa.ForeignKey("usuario.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "data_criacao",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("ix_aviso_autor_id", "aviso", ["autor_id"])
    op.create_index("ix_aviso_data_criacao", "aviso", ["data_criacao"])

    op.create_table(
        "notificacao",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tipo", sa.String(length=20), nullable=False),
        sa.Column(
            "aviso_id",
            sa.Integer(),
            sa.ForeignKey("aviso.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "destinatario_id",
            sa.Integer(),
            sa.ForeignKey("usuario.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("titulo", sa.String(length=150), nullable=False),
        sa.Column("mensagem", sa.Text(), nullable=False),
        sa.Column(
            "data_criacao",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("ix_notificacao_aviso_id", "notificacao", ["aviso_id"])
    op.create_index("ix_notificacao_destinatario_id", "notificacao", ["destinatario_id"])
    op.create_index("ix_notificacao_data_criacao", "notificacao", ["data_criacao"])


def downgrade() -> None:
    op.drop_index("ix_notificacao_data_criacao", table_name="notificacao")
    op.drop_index("ix_notificacao_destinatario_id", table_name="notificacao")
    op.drop_index("ix_notificacao_aviso_id", table_name="notificacao")
    op.drop_table("notificacao")
    op.drop_index("ix_aviso_data_criacao", table_name="aviso")
    op.drop_index("ix_aviso_autor_id", table_name="aviso")
    op.drop_table("aviso")
