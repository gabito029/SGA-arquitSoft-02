"""Raíz de composición de la API del SGA (monolito modular, ADR-001).

Crea la aplicación FastAPI, registra los routers de cada módulo y los manejadores de errores.
La documentación OpenAPI queda en /docs (Swagger UI) y /openapi.json (constitución, principio IV).
"""

from fastapi import FastAPI

from app.core.cabeceras import CacheControlPorDefecto
from app.core.documentacion import ETIQUETAS, TITULO, VERSION, portada
from app.core.instancia import CabeceraInstancia
from app.core.manejadores_errores import registrar_manejadores
from app.core.salud import router as router_salud
from app.modules.catalog.presentacion.router import router as router_catalogo
from app.modules.identity.presentacion.router import router as router_identidad
from app.modules.inventory.presentacion.router import router as router_inventario
from app.modules.reports.infraestructura.aviso_cambios import InvalidarResumen
from app.modules.reports.infraestructura.dependencias import cache_resumen_configurada
from app.modules.reports.presentacion.router import router as router_reportes
from app.modules.requests.infraestructura.aviso_cambios import conectar_aviso
from app.modules.requests.presentacion.router import router as router_requerimientos
from app.modules.requests.presentacion.router_documentos import router as router_documentos

ROUTERS = (
    router_salud,
    router_identidad,
    router_catalogo,
    router_requerimientos,
    router_documentos,
    router_inventario,
    router_reportes,
)


def crear_app() -> FastAPI:
    app = FastAPI(
        title=TITULO,
        version=VERSION,
        description=portada(ROUTERS),
        openapi_tags=ETIQUETAS,
    )
    registrar_manejadores(app)
    # Sin Cache-Control propio, la respuesta es no-store: ninguna CDN guarda datos por usuario.
    app.add_middleware(CacheControlPorDefecto)
    # Qué réplica atendió (006, US5): se agrega al final para estar también en los errores.
    app.add_middleware(CabeceraInstancia)
    for router in ROUTERS:
        app.include_router(router)
    # Los cambios de solicitudes invalidan los contadores del resumen (006, US6), sin que
    # Requerimientos importe Reportes.
    conectar_aviso(InvalidarResumen(cache_resumen_configurada))
    return app


app = crear_app()
