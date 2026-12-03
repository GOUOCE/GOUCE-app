"""add situacao (ativo) and data_atualizacao to aviso for edit and soft delete (HU-023)

Revision ID: 90_avisos_situacao
Revises: 89_rodizio_ativo_unico
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "90_avisos_situacao"
down_revision: Union[str, None] = "89_rodizio_ativo_unico"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "aviso",
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "aviso",
        sa.Column("data_atualizacao", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_aviso_ativo", "aviso", ["ativo"])


def downgrade() -> None:
    op.drop_index("ix_aviso_ativo", table_name="aviso")
    op.drop_column("aviso", "data_atualizacao")
    op.drop_column("aviso", "ativo")
