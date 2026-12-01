"""Guarantee a single active fleet rotation, preserving existing history."""

from alembic import op
import sqlalchemy as sa


revision = "89_rodizio_ativo_unico"
down_revision = "88_create_avisos"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Evita inserções durante a reconciliação de duplicatas e a criação do índice.
    op.execute("LOCK TABLE rodizio_frota IN SHARE ROW EXCLUSIVE MODE")
    op.execute("""
        UPDATE rodizio_frota
        SET ativo = false, atualizado_em = CURRENT_TIMESTAMP
        WHERE ativo = true
          AND id <> (SELECT MAX(id) FROM rodizio_frota WHERE ativo = true)
    """)
    op.create_index(
        "uq_rodizio_frota_ativo", "rodizio_frota", ["ativo"],
        unique=True, postgresql_where=sa.text("ativo"),
    )


def downgrade() -> None:
    op.drop_index("uq_rodizio_frota_ativo", table_name="rodizio_frota")
