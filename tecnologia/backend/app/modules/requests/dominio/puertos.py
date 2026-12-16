"""Puertos del módulo de requerimientos (inversión de dependencias, segregación de interfaces).

Los casos de uso dependen de estas interfaces; los adaptadores viven en ``infraestructura/``.
Python puro: no importa FastAPI ni SQLAlchemy.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from app.modules.audit.dominio.puertos import RegistroAuditoria
from app.modules.catalog.dominio.tipos import Categoria
from app.modules.inventory.dominio.puertos import LineaDespacho
from app.modules.requests.dominio.estado import AccionHistorial, EstadoRequerimiento
from app.modules.requests.dominio.requerimiento import Requerimiento
from app.modules.signing.dominio.contenido_canonico import DocumentoFirmable, Firmante
from app.modules.signing.dominio.puertos import (
    ActaRegistrada,
    FirmaRegistrada,
    VerificacionRequerimiento,
)
from app.modules.signing.dominio.tipos import DecisionFirma, NivelFirma

__all__ = [
    "AlmacenResumen",
    "AvisoItemInusual",
    "AvisoRequerimientoInusual",
    "ConsultaCatalogo",
    "ConsultaUsuarios",
    "DespachoInventario",
    "DetectorInusuales",
    "DetectorNulo",
    "EntradaHistorial",
    "LineaParaEvaluar",
    "FiltroVisibilidad",
    "FirmasRequerimiento",
    "ItemCatalogo",
    "OrganoCatalogo",
    "Pagina",
    "RegistroAuditoria",
    "RegistroHistorial",
    "RepositorioRequerimientos",
    "VerificadorFirmas",
]


# --- Datos que cruzan los puertos ---


@dataclass(frozen=True)
class EntradaHistorial:
    """Una entrada de la línea de tiempo (data-model.md historial_requerimiento)."""

    requerimiento_id: uuid.UUID
    accion: AccionHistorial
    estado_anterior: EstadoRequerimiento | None
    estado_nuevo: EstadoRequerimiento
    usuario_id: uuid.UUID
    rol: str
    organo_id: uuid.UUID
    motivo: str | None = None


@dataclass(frozen=True)
class RegistroHistorial:
    """Una entrada ya guardada de la línea de tiempo, con su fecha y hora."""

    accion: AccionHistorial
    estado_anterior: EstadoRequerimiento | None
    estado_nuevo: EstadoRequerimiento
    usuario_id: uuid.UUID
    rol: str
    organo_id: uuid.UUID
    motivo: str | None
    ocurrido_en: datetime


@dataclass(frozen=True)
class FiltroVisibilidad:
    """Qué requerimientos ve un usuario (data-model.md §7), expresado sin SQL.

    - ``campo``/``valor``: columna de jurisdicción (``unidad_id``, ``gran_unidad_id`` o
      ``almacen_id``) y su valor; ``campo`` None significa "todas las jurisdicciones".
    - ``incluir_borradores``: solo los oficiales de logística ven los BORRADOR de su unidad.
    - ``estados``: si no es None, solo esos estados…
    - ``rechazados_desde``: …más los RECHAZADA cuyo rechazo ocurrió en este estado.
    - ``paso_por``: solo los que alguna vez llegaron a este estado (el COLOGE, FR-007 de 005).
    - ``ninguno``: el usuario no ve nada (por ejemplo, un rol de almacén sin almacén).
    """

    campo: str | None
    valor: uuid.UUID | None
    incluir_borradores: bool
    estados: frozenset[EstadoRequerimiento] | None = None
    rechazados_desde: EstadoRequerimiento | None = None
    paso_por: EstadoRequerimiento | None = None
    ninguno: bool = False


@dataclass(frozen=True)
class DespachoRegistrado:
    """Un despacho del historial (acción DESPACHAR): para el panel del almacenero (006)."""

    requerimiento_id: uuid.UUID
    codigo: str
    unidad_id: uuid.UUID
    usuario_id: uuid.UUID
    ocurrido_en: datetime


@dataclass(frozen=True)
class ConteosUsuario:
    """Lo que el resumen de un usuario necesita contar (incremento 006, HU15)."""

    totales_por_estado: dict[EstadoRequerimiento, int]
    firmadas: int  # solicitudes visibles que el usuario firmó (incluida el acta)
    rechazadas: int  # solicitudes visibles que el usuario rechazó


@dataclass(frozen=True)
class Pagina:
    elementos: list[Requerimiento]
    total: int
    page: int
    size: int
    # Todas las visibles para el usuario, sin el filtro de estado ni la paginación (FR-020 de 004).
    totales_por_estado: dict[EstadoRequerimiento, int]


@dataclass(frozen=True)
class ItemCatalogo:
    id: uuid.UUID
    codigo: str
    nombre: str
    categoria: Categoria
    unidad_medida: str
    valor_unitario: Decimal
    activo: bool


@dataclass(frozen=True)
class OrganoCatalogo:
    id: uuid.UUID
    codigo: str
    nombre: str
    tipo: str
    padre_id: uuid.UUID | None


@dataclass(frozen=True)
class AlmacenResumen:
    id: uuid.UUID
    codigo: str  # el del órgano de servicio al que pertenece (p. ej. SINTE)
    nombre: str


# --- Puertos ---


class RepositorioRequerimientos(Protocol):
    def siguiente_codigo(self, anio: int) -> str:
        """Siguiente ``REQ-AAAA-NNNNNN`` del año, sin colisiones entre transacciones."""
        ...

    def obtener(self, requerimiento_id: uuid.UUID) -> Requerimiento | None: ...

    def obtener_para_actualizar(self, requerimiento_id: uuid.UUID) -> Requerimiento | None:
        """Carga y bloquea la fila (``SELECT … FOR UPDATE``) hasta el fin de la transacción."""
        ...

    def guardar(self, requerimiento: Requerimiento) -> None: ...

    def agregar_historial(self, entrada: EntradaHistorial) -> None: ...

    def historial(self, requerimiento_id: uuid.UUID) -> list[RegistroHistorial]:
        """La línea de tiempo en orden cronológico (solo lectura: no hay editar ni borrar)."""
        ...

    def estado_previo_al_rechazo(self, requerimiento_id: uuid.UUID) -> EstadoRequerimiento | None:
        """Estado en el que se rechazó el requerimiento, o None si no fue rechazado."""
        ...

    def llego_a(self, requerimiento_id: uuid.UUID, estado: EstadoRequerimiento) -> bool:
        """Si el requerimiento pasó alguna vez por ``estado``, según su historial."""
        ...

    def listar_paginado(
        self,
        filtro: FiltroVisibilidad,
        estado: EstadoRequerimiento | None,
        page: int,
        size: int,
    ) -> Pagina: ...

    def conteos_de_usuario(
        self, filtro: FiltroVisibilidad, usuario_id: uuid.UUID
    ) -> ConteosUsuario:
        """Totales por estado de las visibles y cuántas firmó o rechazó el usuario."""
        ...

    def despachos_recientes(self, almacen_id: uuid.UUID, limite: int) -> list[DespachoRegistrado]:
        """Los últimos despachos del almacén, del más nuevo al más antiguo."""
        ...


class ConsultaCatalogo(Protocol):
    """Lo que ``requests`` necesita del catálogo; lo provee el servicio público de ``catalog``."""

    def items(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, ItemCatalogo]: ...

    def organo(self, organo_id: uuid.UUID) -> OrganoCatalogo | None: ...

    def almacen_por_categoria(self, categoria: Categoria) -> uuid.UUID | None: ...

    def almacen(self, almacen_id: uuid.UUID) -> AlmacenResumen | None: ...


class FirmasRequerimiento(Protocol):
    """Lo que ``requests`` necesita del servicio público de ``signing``."""

    def firmar_nivel(
        self,
        documento: DocumentoFirmable,
        nivel: NivelFirma,
        decision: DecisionFirma,
        firmante: Firmante,
    ) -> FirmaRegistrada: ...

    def firmas(self, requerimiento_id: uuid.UUID) -> list[FirmaRegistrada]: ...

    def niveles_firmados(self, requerimiento_id: uuid.UUID) -> set[NivelFirma]: ...

    def registrar_acta(self, firma: FirmaRegistrada, tiene_diferencias: bool) -> ActaRegistrada: ...

    def acta(self, requerimiento_id: uuid.UUID) -> ActaRegistrada | None: ...


class VerificadorFirmas(Protocol):
    """Verificación de integridad que ofrece ``signing`` (FR-024)."""

    def ejecutar(self, documento_actual: DocumentoFirmable) -> VerificacionRequerimiento: ...


class DespachoInventario(Protocol):
    """Lo que ``requests`` necesita del servicio público de ``inventory``."""

    def despachar(
        self,
        *,
        almacen_id: uuid.UUID,
        requerimiento_id: uuid.UUID,
        usuario_id: uuid.UUID,
        lineas: list[LineaDespacho],
    ) -> None:
        """Descuenta el stock y registra los movimientos, o lanza ``StockInsuficiente``."""
        ...


class ConsultaUsuarios(Protocol):
    """Nombres completos de los usuarios; los provee el servicio público de ``identity``."""

    def nombres(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, str]: ...


class AvisoCambios(Protocol):
    """Aviso de que las solicitudes cambiaron (006, US6; contracts/operacion.md §5).

    Se llama **después del commit** de registrar, enviar, firmar o rechazar (incluida la aprobación
    automática), despachar, firmar el acta y anular. Reportes lo implementa para invalidar los
    contadores del resumen sin que Requerimientos lo importe (inversión de dependencias).
    """

    def requerimientos_cambiaron(self) -> None: ...


class SinAviso:
    """Adaptador nulo: nadie escucha los cambios (valor por defecto)."""

    def requerimientos_cambiaron(self) -> None:
        return None


# --- Detector de pedidos inusuales (007; HU16, RF15, ADR-014) ---


@dataclass(frozen=True)
class LineaParaEvaluar:
    item_id: uuid.UUID
    cantidad: int
    monto: Decimal


@dataclass(frozen=True)
class AvisoItemInusual:
    item_id: uuid.UUID
    variable: str  # CANTIDAD | MONTO
    pedido: Decimal
    promedio: Decimal
    factor: Decimal
    referencia: str  # UNIDAD | GENERAL
    motivo: str


@dataclass(frozen=True)
class AvisoRequerimientoInusual:
    modelo_version: str
    evaluado_en: datetime | None
    items: list[AvisoItemInusual]


class DetectorInusuales(Protocol):
    """Puerto del detector (plan de 007, Patrones). Reglas lo implementa con Isolation Forest.

    ``evaluar`` se llama al enviar, dentro de la transacción del envío, y guarda el resultado
    (FR-008). Nunca debe hacer fallar el envío: los adaptadores reales van envueltos en una
    fachada que atrapa cualquier error (FR-007). Solo informa (FR-005).
    """

    def evaluar(
        self, requerimiento_id: uuid.UUID, unidad_id: uuid.UUID, lineas: list[LineaParaEvaluar]
    ) -> None: ...

    def aviso_de(self, requerimiento_id: uuid.UUID) -> AvisoRequerimientoInusual | None: ...


class DetectorNulo:
    """Adaptador sin detector: nunca evalúa ni avisa (DETECTOR_ACTIVO=false o en pruebas)."""

    def evaluar(
        self, requerimiento_id: uuid.UUID, unidad_id: uuid.UUID, lineas: list[LineaParaEvaluar]
    ) -> None:
        return None

    def aviso_de(self, requerimiento_id: uuid.UUID) -> AvisoRequerimientoInusual | None:
        return None
