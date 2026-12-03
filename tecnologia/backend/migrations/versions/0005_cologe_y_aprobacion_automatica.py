"""Autorización del COLOGE y aprobación automática (incremento 005; data-model.md).

Agrega tres valores de enum y exige el motivo en ``APROBACION_AUTOMATICA``. La restricción compara
``accion::text`` porque PostgreSQL no deja usar un valor de enum en la transacción que lo crea.

PostgreSQL no quita valores de un enum: ``downgrade`` solo repone la restricción anterior.

Revision ID: 0005
Revises: 0004
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RESTRICCION = "ck_historial_requerimiento_motivo_obligatorio"
MOTIVO_PRESENTE = "(motivo IS NOT NULL AND btrim(motivo) <> '')"


def _cambiar_restriccion(acciones: str) -> None:
    op.execute(f"ALTER TABLE historial_requerimiento DROP CONSTRAINT {RESTRICCION}")
    op.execute(
        f"ALTER TABLE historial_requerimiento ADD CONSTRAINT {RESTRICCION} "
        f"CHECK (accion::text NOT IN ({acciones}) OR {MOTIVO_PRESENTE})"
    )


def upgrade() -> None:
    op.execute(
        "ALTER TYPE rol ADD VALUE IF NOT EXISTS 'JEFE_LOGISTICA_COLOGE' AFTER 'JEFE_LOGISTICA_GU'"
    )
    op.execute(
        "ALTER TYPE nivel_firma ADD VALUE IF NOT EXISTS 'AUTORIZACION_COLOGE' "
        "AFTER 'CONFORMIDAD_GU'"
    )
    op.execute("ALTER TYPE accion_historial ADD VALUE IF NOT EXISTS 'APROBACION_AUTOMATICA'")
    _cambiar_restriccion("'RECHAZAR', 'ANULAR', 'ENVIO_BLOQUEADO', 'APROBACION_AUTOMATICA'")


def downgrade() -> None:
    _cambiar_restriccion("'RECHAZAR', 'ANULAR', 'ENVIO_BLOQUEADO'")
