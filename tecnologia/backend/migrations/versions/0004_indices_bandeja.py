"""Índices de la bandeja ordenada por fecha (incremento 003; data-model.md §1).

El análisis de EQ-04 en 001 mostró que la bandeja sin filtro de estado
(``WHERE unidad_id = … ORDER BY creado_en DESC, id LIMIT 20``) recorría toda la tabla: los índices
de 001 empiezan por ``(órgano, estado, …)`` y no sirven para ese orden. Estos tres índices sirven a
la bandeja de la unidad, de la Gran Unidad y del almacén. Solo crean índices: ningún dato cambia.

En producción, con la tabla grande y en uso, conviene ``CREATE INDEX CONCURRENTLY`` fuera de una
transacción (ver estrategia-crecimiento-bd.md).

Revision ID: 0004
Revises: 0003
"""

from collections.abc import Sequence

from alembic import op
from sqlalchemy import text

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INDICES = {
    "ix_requerimiento_unidad_creado": "unidad_id",
    "ix_requerimiento_gran_unidad_creado": "gran_unidad_id",
    "ix_requerimiento_almacen_creado": "almacen_id",
}


def upgrade() -> None:
    for nombre, columna in INDICES.items():
        op.create_index(nombre, "requerimiento", [columna, text("creado_en DESC"), "id"])


def downgrade() -> None:
    for nombre in INDICES:
        op.drop_index(nombre, table_name="requerimiento")
