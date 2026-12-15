"""Composición del módulo de requerimientos: arma los casos de uso con sus adaptadores.

``requests`` usa a ``catalog``, ``rules`` y ``audit`` solo a través de sus servicios públicos y de
su composición, nunca de sus tablas (plan → Arquitectura aplicada).
"""

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import obtener_configuracion
from app.modules.audit.infraestructura.dependencias import construir_registro_auditoria
from app.modules.catalog.aplicacion.consultar_catalogo import ConsultarCatalogo
from app.modules.catalog.dominio.tipos import Categoria
from app.modules.catalog.infraestructura.dependencias import construir_consulta_catalogo
from app.modules.identity.infraestructura.dependencias import construir_consulta_usuarios
from app.modules.inventory.infraestructura.dependencias import construir_servicio_despacho
from app.modules.requests.aplicacion.anular_requerimiento import AnularRequerimiento
from app.modules.requests.aplicacion.confirmar_recepcion import ConfirmarRecepcion
from app.modules.requests.aplicacion.consultar_acta import ConsultarActa, VerificarIntegridad
from app.modules.requests.aplicacion.consultar_documento import ArmadorDocumento, ConsultarDocumento
from app.modules.requests.aplicacion.consultar_firmas import ConsultarFirmas
from app.modules.requests.aplicacion.consultar_historial import ConsultarHistorial
from app.modules.requests.aplicacion.consultar_requerimientos import ConsultarRequerimientos
from app.modules.requests.aplicacion.descargar_pdf import DescargarPdf
from app.modules.requests.aplicacion.despachar_requerimiento import DespacharRequerimiento
from app.modules.requests.aplicacion.enviar_requerimiento import EnviarRequerimiento
from app.modules.requests.aplicacion.firmar_requerimiento import FirmarRequerimiento
from app.modules.requests.aplicacion.registrar_requerimiento import RegistrarRequerimiento
from app.modules.requests.aplicacion.verificar_pdf_subido import VerificarPdfSubido
from app.modules.requests.dominio.puertos import AlmacenResumen, ItemCatalogo, OrganoCatalogo
from app.modules.requests.infraestructura.repositorio_postgres import (
    LecturaPedidosAprobadosPostgres,
    RepositorioRequerimientosPostgres,
)
from app.modules.rules.dominio.regla_aprobacion import (
    PoliticaAprobacion,
    ReglaAutomaticaBajoRiesgo,
    ReglaCologePorCategoriaOMonto,
)
from app.modules.rules.infraestructura.dependencias import construir_detector
from app.modules.signing.infraestructura.dependencias import (
    construir_emitir_documento,
    construir_servicio_firma,
    construir_verificador,
    construir_verificar_pdf,
)


class ConsultaCatalogoServicio:
    """Adaptador del puerto ``ConsultaCatalogo`` sobre el servicio público del catálogo."""

    def __init__(self, catalogo: ConsultarCatalogo) -> None:
        self._catalogo = catalogo

    def items(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, ItemCatalogo]:
        return {
            i.id: ItemCatalogo(
                id=i.id,
                codigo=i.codigo,
                nombre=i.nombre,
                categoria=i.categoria,
                unidad_medida=i.unidad_medida,
                valor_unitario=Decimal(i.valor_unitario),
                activo=i.activo,
            )
            for i in self._catalogo.items_por_id(ids).values()
        }

    def organo(self, organo_id: uuid.UUID) -> OrganoCatalogo | None:
        o = self._catalogo.organo(organo_id)
        if o is None:
            return None
        return OrganoCatalogo(
            id=o.id, codigo=o.codigo, nombre=o.nombre, tipo=o.tipo, padre_id=o.padre_id
        )

    def almacen_por_categoria(self, categoria: Categoria) -> uuid.UUID | None:
        a = self._catalogo.almacen_por_categoria(categoria)
        return a.id if a else None

    def almacen(self, almacen_id: uuid.UUID) -> AlmacenResumen | None:
        a = self._catalogo.almacen(almacen_id)
        if a is None:
            return None
        servicio = self._catalogo.organo(a.organo_id)
        return AlmacenResumen(id=a.id, codigo=servicio.codigo if servicio else "", nombre=a.nombre)


def _catalogo(sesion: Session) -> ConsultaCatalogoServicio:
    return ConsultaCatalogoServicio(construir_consulta_catalogo(sesion))


def construir_registrar(sesion: Session) -> RegistrarRequerimiento:
    return RegistrarRequerimiento(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        catalogo=_catalogo(sesion),
        auditoria=construir_registro_auditoria(sesion),
    )


def construir_enviar(sesion: Session) -> EnviarRequerimiento:
    return EnviarRequerimiento(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        catalogo=_catalogo(sesion),
        auditoria=construir_registro_auditoria(sesion),
        detector=construir_detector(sesion),
    )


def construir_politica_aprobacion() -> PoliticaAprobacion:
    """Las reglas y sus umbrales salen de la configuración (RF04, ADR-008)."""
    configuracion = obtener_configuracion()
    return PoliticaAprobacion(
        cologe=ReglaCologePorCategoriaOMonto(configuracion.umbral_monto_alto),
        automatica=ReglaAutomaticaBajoRiesgo(configuracion.umbral_aprobacion_automatica),
    )


def construir_firmar(sesion: Session) -> FirmarRequerimiento:
    return FirmarRequerimiento(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        firmas=construir_servicio_firma(sesion),
        auditoria=construir_registro_auditoria(sesion),
        regla=construir_politica_aprobacion(),
    )


def construir_despachar(sesion: Session) -> DespacharRequerimiento:
    return DespacharRequerimiento(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        inventario=construir_servicio_despacho(sesion),
        auditoria=construir_registro_auditoria(sesion),
    )


def construir_anular(sesion: Session) -> AnularRequerimiento:
    return AnularRequerimiento(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        auditoria=construir_registro_auditoria(sesion),
    )


def construir_confirmar_recepcion(sesion: Session) -> ConfirmarRecepcion:
    return ConfirmarRecepcion(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        firmas=construir_servicio_firma(sesion),
        auditoria=construir_registro_auditoria(sesion),
    )


def construir_consultar_acta(sesion: Session) -> ConsultarActa:
    return ConsultarActa(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        firmas=construir_servicio_firma(sesion),
        usuarios=construir_consulta_usuarios(sesion),
        catalogo=_catalogo(sesion),
    )


def construir_verificar(sesion: Session) -> VerificarIntegridad:
    return VerificarIntegridad(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        verificador=construir_verificador(sesion),
        usuarios=construir_consulta_usuarios(sesion),
    )


def construir_consultar_firmas(sesion: Session) -> ConsultarFirmas:
    return ConsultarFirmas(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        firmas=construir_servicio_firma(sesion),
        usuarios=construir_consulta_usuarios(sesion),
        catalogo=_catalogo(sesion),
    )


def construir_consultar_historial(sesion: Session) -> ConsultarHistorial:
    return ConsultarHistorial(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        usuarios=construir_consulta_usuarios(sesion),
        catalogo=_catalogo(sesion),
    )


def construir_lectura_aprobados(sesion: Session) -> LecturaPedidosAprobadosPostgres:
    """Para el comando ``entrenar`` del detector (007, aclaración Q3)."""
    return LecturaPedidosAprobadosPostgres(sesion, _catalogo(sesion))


def construir_consultar(sesion: Session) -> ConsultarRequerimientos:
    return ConsultarRequerimientos(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        catalogo=_catalogo(sesion),
        detector=construir_detector(sesion),
    )


# --- Incremento 002: documento oficial y PDF ---


def construir_armador_documento(sesion: Session) -> ArmadorDocumento:
    return ArmadorDocumento(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        firmas=construir_servicio_firma(sesion),
        usuarios=construir_consulta_usuarios(sesion),
        catalogo=_catalogo(sesion),
    )


def construir_consultar_documento(sesion: Session) -> ConsultarDocumento:
    return ConsultarDocumento(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        armador=construir_armador_documento(sesion),
    )


def construir_descargar_pdf(sesion: Session) -> DescargarPdf:
    return DescargarPdf(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        armador=construir_armador_documento(sesion),
        emisor=construir_emitir_documento(sesion),
    )


def construir_verificar_pdf_subido(sesion: Session) -> VerificarPdfSubido:
    """Verificación de un PDF subido (002, US5): pasos 1 y 4 aquí, 2, 3, 5 y 6 en signing."""
    return VerificarPdfSubido(
        repositorio=RepositorioRequerimientosPostgres(sesion),
        verificador_pdf=construir_verificar_pdf(sesion),
        verificador_firmas=construir_verificador(sesion),
        armador=construir_armador_documento(sesion),
        tamano_maximo=obtener_configuracion().pdf_tamano_maximo,
    )
