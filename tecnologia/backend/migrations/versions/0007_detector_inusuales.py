"""Detector de pedidos inusuales (incremento 007; specs/007-…/data-model.md §1 y §2).

- ``historial_pedido``: base del entrenamiento y de los promedios del Isolation Forest (ADR-014).
  No es una solicitud: no aparece en bandejas, resúmenes ni auditoría.
- ``aviso_inusual``: el resultado de evaluar una solicitud al enviarla (FR-008); una fila por ítem
  marcado o una de cabecera "evaluada, sin avisos" con ``item_id`` nulo.

Revision ID: 0007
Revises: 0006
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "historial_pedido",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("unidad_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("monto", sa.Numeric(14, 2), nullable=False),
        sa.Column("pedido_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("origen", sa.Text(), nullable=False),
        sa.Column("requerimiento_id", sa.Uuid(), nullable=True),
        sa.CheckConstraint("cantidad > 0", name=op.f("ck_historial_pedido_cantidad_positiva")),
        sa.CheckConstraint("monto >= 0", name=op.f("ck_historial_pedido_monto_no_negativo")),
        sa.CheckConstraint(
            "origen IN ('SEMILLA', 'SOLICITUD')", name=op.f("ck_historial_pedido_origen_valido")
        ),
        sa.ForeignKeyConstraint(
            ["item_id"], ["item.id"], name=op.f("fk_historial_pedido_item_id_item")
        ),
        sa.ForeignKeyConstraint(
            ["unidad_id"], ["organo.id"], name=op.f("fk_historial_pedido_unidad_id_organo")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_historial_pedido")),
    )
    op.create_index("ix_historial_pedido_unidad_item", "historial_pedido", ["unidad_id", "item_id"])
    op.create_index(
        "uq_historial_pedido_requerimiento_item",
        "historial_pedido",
        ["requerimiento_id", "item_id"],
        unique=True,
        postgresql_where=sa.text("requerimiento_id IS NOT NULL"),
    )

    op.create_table(
        "aviso_inusual",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("requerimiento_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=True),
        sa.Column("cantidad", sa.Integer(), nullable=True),
        sa.Column("pedido", sa.Numeric(14, 2), nullable=True),
        sa.Column("promedio", sa.Numeric(14, 2), nullable=True),
        sa.Column("factor", sa.Numeric(6, 2), nullable=True),
        sa.Column("referencia", sa.Text(), nullable=True),
        sa.Column("variable", sa.Text(), nullable=True),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("modelo_version", sa.Text(), nullable=False),
        sa.Column(
            "evaluado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "referencia IS NULL OR referencia IN ('UNIDAD', 'GENERAL')",
            name=op.f("ck_aviso_inusual_referencia_valida"),
        ),
        sa.CheckConstraint(
            "variable IS NULL OR variable IN ('CANTIDAD', 'MONTO')",
            name=op.f("ck_aviso_inusual_variable_valida"),
        ),
        sa.ForeignKeyConstraint(
            ["item_id"], ["item.id"], name=op.f("fk_aviso_inusual_item_id_item")
        ),
        sa.ForeignKeyConstraint(
            ["requerimiento_id"],
            ["requerimiento.id"],
            name=op.f("fk_aviso_inusual_requerimiento_id_requerimiento"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_aviso_inusual")),
    )
    op.create_index("ix_aviso_inusual_requerimiento", "aviso_inusual", ["requerimiento_id"])


def downgrade() -> None:
    op.drop_index("ix_aviso_inusual_requerimiento", table_name="aviso_inusual")
    op.drop_table("aviso_inusual")
    op.drop_index("uq_historial_pedido_requerimiento_item", table_name="historial_pedido")
    op.drop_index("ix_historial_pedido_unidad_item", table_name="historial_pedido")
    op.drop_table("historial_pedido")
