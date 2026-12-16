"""Tablas del detector de pedidos inusuales (007, ADR-014; data-model.md §1 y §2).

Son del módulo Reglas. ``historial_pedido`` no es una solicitud: no aparece en bandejas,
resúmenes, paneles ni auditoría (aclaración Q1).
"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_datos import Base


class HistorialPedidoModelo(Base):
    __tablename__ = "historial_pedido"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="cantidad_positiva"),
        CheckConstraint("monto >= 0", name="monto_no_negativo"),
        CheckConstraint("origen IN ('SEMILLA', 'SOLICITUD')", name="origen_valido"),
        # Promedios por unidad e ítem (data-model.md §1).
        Index("ix_historial_pedido_unidad_item", "unidad_id", "item_id"),
        # Reentrenar no duplica las líneas de solicitudes reales.
        Index(
            "uq_historial_pedido_requerimiento_item",
            "requerimiento_id",
            "item_id",
            unique=True,
            postgresql_where=text("requerimiento_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()")
    )
    unidad_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organo.id"))
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("item.id"))
    cantidad: Mapped[int] = mapped_column(Integer)
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    pedido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    origen: Mapped[str] = mapped_column(Text)
    # Sin FK: el historial no se acopla al ciclo de vida de la solicitud.
    requerimiento_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class AvisoInusualModelo(Base):
    __tablename__ = "aviso_inusual"
    __table_args__ = (
        CheckConstraint(
            "referencia IS NULL OR referencia IN ('UNIDAD', 'GENERAL')", name="referencia_valida"
        ),
        CheckConstraint(
            "variable IS NULL OR variable IN ('CANTIDAD', 'MONTO')", name="variable_valida"
        ),
        Index("ix_aviso_inusual_requerimiento", "requerimiento_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    requerimiento_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("requerimiento.id"))
    # Nulo en la fila de cabecera "evaluada, sin avisos" (data-model.md §2).
    item_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("item.id"))
    cantidad: Mapped[int | None] = mapped_column(Integer)
    # Lo pedido en la variable del motivo: unidades (CANTIDAD) o soles (MONTO).
    pedido: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    promedio: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    factor: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    referencia: Mapped[str | None] = mapped_column(Text)
    variable: Mapped[str | None] = mapped_column(Text)
    motivo: Mapped[str | None] = mapped_column(Text)
    modelo_version: Mapped[str] = mapped_column(Text)
    evaluado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
