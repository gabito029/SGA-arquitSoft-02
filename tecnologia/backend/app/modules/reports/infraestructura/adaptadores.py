"""Adaptadores de Reportes sobre los casos de uso públicos de los demás módulos (ADR-001).

Ninguno toca tablas ni modelos de otro módulo: solo llaman a sus servicios de aplicación.
"""

import uuid

from app.modules.catalog.aplicacion.consultar_catalogo import ConsultarCatalogo
from app.modules.identity.aplicacion.consultar_usuarios import ConsultarUsuarios
from app.modules.identity.dominio.rol import Rol
from app.modules.inventory.aplicacion.servicio_despacho import ServicioDespacho
from app.modules.reports.dominio.puertos import Aprobada, Conteos, Despacho, Lector, Saldo
from app.modules.reports.dominio.vistas import ItemPanel, Referencia
from app.modules.requests.aplicacion.consultar_requerimientos import ConsultarRequerimientos
from app.modules.requests.aplicacion.politica_acceso import Actor


def _actor(lector: Lector) -> Actor:
    return Actor(
        id=lector.id, rol=Rol(lector.rol), organo_id=lector.organo_id, almacen_id=lector.almacen_id
    )


class InventarioDesdeDespacho:
    def __init__(self, servicio: ServicioDespacho) -> None:
        self._servicio = servicio

    def saldos(self, almacen_id: uuid.UUID) -> list[Saldo]:
        return [
            Saldo(item_id=s.item_id, cantidad=s.cantidad, umbral=s.umbral)
            for s in self._servicio.stock_con_umbral(almacen_id)
        ]


class RequerimientosDesdeConsulta:
    def __init__(self, consulta: ConsultarRequerimientos) -> None:
        self._consulta = consulta

    def por_despachar(self, lector: Lector) -> list[Aprobada]:
        return [
            Aprobada(
                id=v.id,
                codigo=v.codigo,
                unidad=v.unidad.codigo,
                monto_total=v.monto_total,
                aprobada_en=v.actualizado_en,
            )
            for v in self._consulta.por_despachar(_actor(lector))
        ]

    def despachos_recientes(self, lector: Lector, limite: int) -> list[Despacho]:
        return [
            Despacho(
                id=d.id,
                codigo=d.codigo,
                unidad=d.unidad.codigo,
                usuario_id=d.usuario_id,
                despachado_en=d.despachado_en,
            )
            for d in self._consulta.despachos_recientes(_actor(lector), limite)
        ]

    def conteos(self, lector: Lector) -> Conteos:
        c = self._consulta.resumen_por_usuario(_actor(lector))
        return Conteos(
            totales_por_estado={str(e): n for e, n in c.totales_por_estado.items()},
            firmadas=c.firmadas,
            rechazadas=c.rechazadas,
        )


class CatalogoDesdeConsulta:
    def __init__(self, consulta: ConsultarCatalogo) -> None:
        self._consulta = consulta

    def almacen(self, almacen_id: uuid.UUID) -> Referencia | None:
        a = self._consulta.almacen(almacen_id)
        if a is None:
            return None
        # El código del almacén es el de su órgano de servicio (SINTE, SMGE).
        servicio = self._consulta.organo(a.organo_id)
        return Referencia(a.id, servicio.codigo if servicio else "", a.nombre)

    def items(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, ItemPanel]:
        return {
            i.id: ItemPanel(i.id, i.codigo, i.nombre, i.unidad_medida)
            for i in self._consulta.items_por_id(ids).values()
        }


class UsuariosDesdeIdentidad:
    def __init__(self, consulta: ConsultarUsuarios) -> None:
        self._consulta = consulta

    def nombres(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
        return self._consulta.nombres(ids)
