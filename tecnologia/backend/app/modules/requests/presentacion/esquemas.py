"""Esquemas de entrada y salida de requerimientos (contracts/openapi.yaml: RequerimientoEntrada,
Requerimiento, PaginaRequerimientos)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.modules.catalog.dominio.tipos import Categoria
from app.modules.identity.dominio.rol import Rol
from app.modules.requests.aplicacion.confirmar_recepcion import LineaRecepcion
from app.modules.requests.aplicacion.consultar_acta import VistaActa, VistaVerificacion
from app.modules.requests.aplicacion.consultar_documento import VistaDocumento
from app.modules.requests.aplicacion.consultar_firmas import VistaFirma
from app.modules.requests.aplicacion.consultar_historial import VistaHistorial
from app.modules.requests.aplicacion.consultar_requerimientos import (
    PaginaVistas,
    Resumen,
    VistaAvisoInusual,
    VistaItem,
    VistaRequerimiento,
)
from app.modules.requests.aplicacion.despachar_requerimiento import CantidadDespacho
from app.modules.requests.aplicacion.politica_acceso import Accion
from app.modules.requests.aplicacion.registrar_requerimiento import LineaEntrada
from app.modules.requests.aplicacion.verificar_pdf_subido import VistaVerificacionPdf
from app.modules.requests.dominio.estado import AccionHistorial, EstadoRequerimiento
from app.modules.signing.dominio.documento import Referencia, SelloDocumento, TipoDocumento
from app.modules.signing.dominio.tipos import DecisionFirma, NivelFirma, ResultadoVerificacion

# --- Entrada ---


class LineaRequerimientoEntrada(BaseModel):
    item_id: uuid.UUID
    cantidad: int = Field(ge=1, description="Cantidad entera positiva")


class RequerimientoEntrada(BaseModel):
    items: list[LineaRequerimientoEntrada] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def _sin_repetidos(
        cls, items: list[LineaRequerimientoEntrada]
    ) -> list[LineaRequerimientoEntrada]:
        ids = [i.item_id for i in items]
        if len(set(ids)) != len(ids):
            raise ValueError("La solicitud no puede repetir un ítem.")
        return items

    def a_lineas(self) -> list[LineaEntrada]:
        return [LineaEntrada(item_id=i.item_id, cantidad=i.cantidad) for i in self.items]


# --- Salida ---


class OrganoResumenSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    nombre: str

    @classmethod
    def desde(cls, r: Resumen | None) -> "OrganoResumenSalida | None":
        return cls(id=r.id, codigo=r.codigo, nombre=r.nombre) if r else None


class ItemSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    nombre: str
    categoria: Categoria
    unidad_medida: str
    valor_unitario: str


class ItemRequerimientoSalida(BaseModel):
    item: ItemSalida
    cantidad_solicitada: int
    cantidad_despachada: int | None = None
    cantidad_recibida: int | None = None
    observacion: str | None = None

    @classmethod
    def desde_vista(cls, i: VistaItem) -> "ItemRequerimientoSalida":
        return cls(
            item=ItemSalida(
                id=i.item.id,
                codigo=i.item.codigo,
                nombre=i.item.nombre,
                categoria=i.item.categoria,
                unidad_medida=i.item.unidad_medida,
                valor_unitario=f"{i.item.valor_unitario:.2f}",
            ),
            cantidad_solicitada=i.cantidad_solicitada,
            cantidad_despachada=i.cantidad_despachada,
            cantidad_recibida=i.cantidad_recibida,
            observacion=i.observacion,
        )


class ItemInusualSalida(BaseModel):
    item_id: uuid.UUID
    codigo: str
    nombre: str
    variable: Literal["CANTIDAD", "MONTO"]
    pedido: str
    promedio: str
    factor: str
    referencia: Literal["UNIDAD", "GENERAL"]
    motivo: str


class AvisoInusualSalida(BaseModel):
    """Aviso de pedido inusual (007; HU16, RF15; contracts/detalle-aviso.md). Solo informa."""

    mensaje: str
    modelo_version: str
    evaluado_en: datetime | None
    items: list[ItemInusualSalida]

    @classmethod
    def desde(cls, v: VistaAvisoInusual | None) -> "AvisoInusualSalida | None":
        if v is None:
            return None
        return cls(
            mensaje=v.mensaje,
            modelo_version=v.modelo_version,
            evaluado_en=v.evaluado_en,
            items=[
                ItemInusualSalida(
                    item_id=i.item_id,
                    codigo=i.codigo,
                    nombre=i.nombre,
                    variable=i.variable,  # type: ignore[arg-type]
                    pedido=_decimal(i.pedido),
                    promedio=f"{i.promedio:.2f}",
                    factor=f"{i.factor:.2f}",
                    referencia=i.referencia,  # type: ignore[arg-type]
                    motivo=i.motivo,
                )
                for i in v.items
            ],
        )


def _decimal(valor: Decimal) -> str:
    """Entero sin decimales ("400") o con dos ("12000.00")."""
    return str(int(valor)) if valor == int(valor) else f"{valor:.2f}"


class RequerimientoSalida(BaseModel):
    id: uuid.UUID
    codigo: str
    estado: EstadoRequerimiento
    categoria: Categoria
    unidad: OrganoResumenSalida
    gran_unidad: OrganoResumenSalida | None = None
    almacen: OrganoResumenSalida | None = None
    monto_total: str | None = None
    items: list[ItemRequerimientoSalida]
    creado_en: datetime | None
    actualizado_en: datetime | None = None
    acciones_disponibles: list[Accion]
    aviso_inusual: AvisoInusualSalida | None = Field(
        default=None,
        description=(
            "Aviso de pedido inusual del detector local (007; HU16, RF15, ADR-014). Solo informa: "
            "no cambia el estado ni las acciones. Es null para el oficial de logística, si la "
            "solicitud no se evaluó o si no se marcó ningún ítem."
        ),
    )

    @classmethod
    def desde_vista(cls, v: VistaRequerimiento) -> "RequerimientoSalida":
        return cls(
            id=v.id,
            codigo=v.codigo,
            estado=v.estado,
            categoria=v.categoria,
            unidad=OrganoResumenSalida(
                id=v.unidad.id, codigo=v.unidad.codigo, nombre=v.unidad.nombre
            ),
            gran_unidad=OrganoResumenSalida.desde(v.gran_unidad),
            almacen=OrganoResumenSalida.desde(v.almacen),
            monto_total=f"{v.monto_total:.2f}" if v.monto_total is not None else None,
            items=[ItemRequerimientoSalida.desde_vista(i) for i in v.items],
            creado_en=v.creado_en,
            actualizado_en=v.actualizado_en,
            acciones_disponibles=v.acciones_disponibles,
            aviso_inusual=AvisoInusualSalida.desde(v.aviso_inusual),
        )


class DecisionFirmaEntrada(BaseModel):
    decision: DecisionFirma
    motivo: str | None = Field(
        default=None,
        min_length=5,
        max_length=500,
        description="Obligatorio cuando decision = RECHAZAR",
    )
    documento_revisado: bool = Field(
        description="«He revisado el documento»: debe ser true para firmar o rechazar.",
    )

    @field_validator("documento_revisado")
    @classmethod
    def _revisado(cls, valor: bool) -> bool:
        if valor is not True:
            raise ValueError("Debe confirmar que revisó el documento antes de firmar.")
        return valor


class MotivoEntrada(BaseModel):
    motivo: str = Field(min_length=5, max_length=500, description="Motivo obligatorio")


class LineaDespachoEntrada(BaseModel):
    item_id: uuid.UUID
    cantidad: int = Field(ge=0, description="Cantidad entera ≥ 0, sin superar lo solicitado")


class DespachoEntrada(BaseModel):
    items: list[LineaDespachoEntrada] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def _sin_repetidos(cls, items: list[LineaDespachoEntrada]) -> list[LineaDespachoEntrada]:
        ids = [i.item_id for i in items]
        if len(set(ids)) != len(ids):
            raise ValueError("El despacho no puede repetir un ítem.")
        return items

    def a_cantidades(self) -> list[CantidadDespacho]:
        return [CantidadDespacho(item_id=i.item_id, cantidad=i.cantidad) for i in self.items]


class FirmaSalida(BaseModel):
    id: uuid.UUID
    nivel: NivelFirma
    decision: DecisionFirma
    firmante: str = Field(description="Nombre completo")
    rol: Rol
    organo: OrganoResumenSalida
    huella_sha256: str
    metodo: str
    firmado_en: datetime

    @classmethod
    def desde_vista(cls, v: VistaFirma) -> "FirmaSalida":
        return cls(
            id=v.id,
            nivel=v.nivel,
            decision=v.decision,
            firmante=v.firmante,
            rol=Rol(v.rol),
            organo=OrganoResumenSalida(
                id=v.organo.id, codigo=v.organo.codigo, nombre=v.organo.nombre
            ),
            huella_sha256=v.huella_sha256,
            metodo=v.metodo,
            firmado_en=v.firmado_en,
        )


class LineaActaEntrada(BaseModel):
    item_id: uuid.UUID
    cantidad_recibida: int = Field(ge=0, description="Cantidad entera recibida, ≥ 0")
    observacion: str | None = Field(default=None, max_length=500)


class ActaEntrada(BaseModel):
    items: list[LineaActaEntrada] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def _sin_repetidos(cls, items: list[LineaActaEntrada]) -> list[LineaActaEntrada]:
        ids = [i.item_id for i in items]
        if len(set(ids)) != len(ids):
            raise ValueError("El acta no puede repetir un ítem.")
        return items

    def a_recepcion(self) -> list[LineaRecepcion]:
        return [
            LineaRecepcion(
                item_id=i.item_id, cantidad_recibida=i.cantidad_recibida, observacion=i.observacion
            )
            for i in self.items
        ]


class ActaSalida(BaseModel):
    id: uuid.UUID
    requerimiento_id: uuid.UUID
    firma: FirmaSalida
    tiene_diferencias: bool
    items: list[ItemRequerimientoSalida]

    @classmethod
    def desde_vista(cls, v: VistaActa) -> "ActaSalida":
        return cls(
            id=v.id,
            requerimiento_id=v.requerimiento_id,
            firma=FirmaSalida.desde_vista(v.firma),
            tiene_diferencias=v.tiene_diferencias,
            items=[ItemRequerimientoSalida.desde_vista(i) for i in v.items],
        )


class VerificacionFirmaSalida(BaseModel):
    firma_id: uuid.UUID
    nivel: NivelFirma
    resultado: ResultadoVerificacion
    firmante: str
    firmado_en: datetime


class VerificacionSalida(BaseModel):
    requerimiento_id: uuid.UUID
    resultado: ResultadoVerificacion = Field(
        description="ALTERADA si cualquiera de las firmas no se verifica"
    )
    firmas: list[VerificacionFirmaSalida]

    @classmethod
    def desde_vista(cls, v: VistaVerificacion) -> "VerificacionSalida":
        return cls(
            requerimiento_id=v.requerimiento_id,
            resultado=v.resultado,
            firmas=[
                VerificacionFirmaSalida(
                    firma_id=f.firma_id,
                    nivel=f.nivel,
                    resultado=f.resultado,
                    firmante=f.firmante,
                    firmado_en=f.firmado_en,
                )
                for f in v.firmas
            ],
        )


class EntradaHistorialSalida(BaseModel):
    accion: AccionHistorial
    estado_anterior: EstadoRequerimiento | None = None
    estado_nuevo: EstadoRequerimiento
    usuario: str = Field(description="Nombre completo")
    rol: Rol
    organo: OrganoResumenSalida
    motivo: str | None = None
    ocurrido_en: datetime

    @classmethod
    def desde_vista(cls, v: VistaHistorial) -> "EntradaHistorialSalida":
        return cls(
            accion=v.accion,
            estado_anterior=v.estado_anterior,
            estado_nuevo=v.estado_nuevo,
            usuario=v.usuario,
            rol=Rol(v.rol),
            organo=OrganoResumenSalida(
                id=v.organo.id, codigo=v.organo.codigo, nombre=v.organo.nombre
            ),
            motivo=v.motivo,
            ocurrido_en=v.ocurrido_en,
        )


class PaginaRequerimientosSalida(BaseModel):
    items: list[RequerimientoSalida]
    total: int
    page: int
    size: int
    totales_por_estado: dict[EstadoRequerimiento, int]

    @classmethod
    def desde_pagina(cls, p: PaginaVistas) -> "PaginaRequerimientosSalida":
        return cls(
            items=[RequerimientoSalida.desde_vista(v) for v in p.items],
            total=p.total,
            page=p.page,
            size=p.size,
            totales_por_estado=p.totales_por_estado,
        )


# --- Documento oficial (incremento 002; contrato Documento) ---


class ReferenciaSalida(BaseModel):
    codigo: str
    nombre: str

    @classmethod
    def desde(cls, r: Referencia | None) -> "ReferenciaSalida | None":
        return None if r is None else cls(codigo=r.codigo, nombre=r.nombre)


class SelloSalida(BaseModel):
    firma_id: uuid.UUID
    nivel: NivelFirma
    decision: DecisionFirma
    firmante: str
    rol: Rol
    organo: ReferenciaSalida
    firmado_en: datetime
    metodo: str
    huella_sha256: str
    motivo: str | None = None

    @classmethod
    def desde(cls, s: SelloDocumento) -> "SelloSalida":
        return cls(
            firma_id=s.firma_id,
            nivel=s.nivel,
            decision=s.decision,
            firmante=s.firmante,
            rol=Rol(s.rol),
            organo=ReferenciaSalida(codigo=s.organo.codigo, nombre=s.organo.nombre),
            firmado_en=s.firmado_en,
            metodo=s.metodo,
            huella_sha256=s.huella_sha256,
            motivo=s.motivo,
        )


class LineaDocumentoSalida(BaseModel):
    codigo: str
    descripcion: str
    unidad_medida: str
    categoria: str
    cantidad_solicitada: int
    cantidad_despachada: int | None = Field(default=None, description="Solo en ACTA")
    cantidad_recibida: int | None = Field(default=None, description="Solo en ACTA")
    observacion: str | None = Field(default=None, description="Solo en ACTA")


class DocumentoSalida(BaseModel):
    tipo: TipoDocumento
    requerimiento_id: uuid.UUID
    codigo: str = Field(description="Número del requerimiento, p. ej. REQ-2026-000001")
    unidad: ReferenciaSalida
    gran_unidad: ReferenciaSalida | None
    almacen: ReferenciaSalida | None
    fecha: datetime | None
    items: list[LineaDocumentoSalida]
    sellos: list[SelloSalida]
    tiene_diferencias: bool | None = Field(default=None, description="Solo en ACTA")
    huella_contenido: str = Field(description="SHA-256 del contenido del documento (en el PDF)")
    pdf_disponible: bool = Field(description="True si ya tiene al menos una firma")

    @classmethod
    def desde_vista(cls, v: VistaDocumento) -> "DocumentoSalida":
        d = v.documento
        return cls(
            tipo=d.tipo,
            requerimiento_id=d.requerimiento_id,
            codigo=d.numero,
            unidad=ReferenciaSalida(codigo=d.unidad.codigo, nombre=d.unidad.nombre),
            gran_unidad=ReferenciaSalida.desde(d.gran_unidad),
            almacen=ReferenciaSalida.desde(d.almacen),
            fecha=d.fecha,
            items=[
                LineaDocumentoSalida(
                    codigo=li.codigo,
                    descripcion=li.descripcion,
                    unidad_medida=li.unidad_medida,
                    categoria=li.categoria,
                    cantidad_solicitada=li.cantidad_solicitada,
                    cantidad_despachada=li.cantidad_despachada,
                    cantidad_recibida=li.cantidad_recibida,
                    observacion=li.observacion,
                )
                for li in d.lineas
            ],
            sellos=[SelloSalida.desde(s) for s in d.sellos],
            tiene_diferencias=d.tiene_diferencias,
            huella_contenido=v.huella_contenido,
            pdf_disponible=v.pdf_disponible,
        )


# --- Verificación de un PDF subido (incremento 002, US5) ---


class DocumentoVerificadoSalida(BaseModel):
    codigo_verificacion: str
    tipo: TipoDocumento
    requerimiento_id: uuid.UUID
    requerimiento_codigo: str
    emitido_en: datetime
    sellos: list[SelloSalida] = Field(description="Los sellos que contiene el documento emitido")


class VerificacionPdfSalida(BaseModel):
    resultado: str = Field(description="AUTENTICO o ALTERADO")
    motivo: str
    documento: DocumentoVerificadoSalida | None = Field(
        default=None, description="null si el archivo no corresponde a un documento emitido"
    )

    @classmethod
    def desde_vista(cls, v: VistaVerificacionPdf) -> "VerificacionPdfSalida":
        documento = None
        if v.emitido is not None and v.requerimiento_codigo is not None:
            documento = DocumentoVerificadoSalida(
                codigo_verificacion=v.emitido.codigo_verificacion,
                tipo=v.emitido.tipo,
                requerimiento_id=v.emitido.requerimiento_id,
                requerimiento_codigo=v.requerimiento_codigo,
                emitido_en=v.emitido.emitido_en,
                sellos=[SelloSalida.desde(s) for s in v.documento.sellos] if v.documento else [],
            )
        return cls(resultado=v.resultado, motivo=v.motivo, documento=documento)
