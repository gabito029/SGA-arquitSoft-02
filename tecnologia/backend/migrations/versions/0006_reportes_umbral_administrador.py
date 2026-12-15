"""Paneles y administrador general (incremento 006; specs/006-…/data-model.md §1).

- Rol ``ADMINISTRADOR`` (octavo rol de ADR-006). ``ALTER TYPE ... ADD VALUE`` va en un bloque
  autocommit: PostgreSQL no deja usar un valor de enum en la transacción que lo crea.
- ``stock.umbral`` (RF09): alerta si ``cantidad < umbral``; 0 significa sin alerta.
- Índices del historial para el resumen de HU15 (respondidas por usuario) y los despachos
  recientes del panel de HU14 (research R5).

PostgreSQL no quita valores de un enum: ``downgrade`` deja ``ADMINISTRADOR`` en el tipo ``rol``.

Revision ID: 0006
Revises: 0005
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE rol ADD VALUE IF NOT EXISTS 'ADMINISTRADOR' AFTER 'AUDITOR'")
    op.add_column(
        "stock", sa.Column("umbral", sa.Integer(), server_default=sa.text("0"), nullable=False)
    )
    op.create_check_constraint(op.f("ck_stock_umbral_no_negativo"), "stock", "umbral >= 0")
    op.create_index(
        "ix_historial_usuario_accion",
        "historial_requerimiento",
        ["usuario_id", "accion", "requerimiento_id"],
    )
    op.create_index(
        "ix_historial_accion_ocurrido",
        "historial_requerimiento",
        ["accion", sa.text("ocurrido_en DESC")],
    )


def downgrade() -> None:
    op.drop_index("ix_historial_accion_ocurrido", table_name="historial_requerimiento")
    op.drop_index("ix_historial_usuario_accion", table_name="historial_requerimiento")
    op.drop_constraint(op.f("ck_stock_umbral_no_negativo"), "stock", type_="check")
    op.drop_column("stock", "umbral")
