"""Cabeceras de caché de la API (incremento 003; contracts/cabeceras-http.md; FR-015).

Las respuestas de la API tienen datos por usuario: ninguna CDN ni caché compartida debe guardarlas.
Si un endpoint no fija su propio ``Cache-Control`` (el catálogo usa ``private, max-age=300``), este
middleware agrega ``no-store``. Es un middleware ASGI puro: no altera el cuerpo ni las respuestas
en streaming (los PDF).
"""

from starlette.types import ASGIApp, Message, Receive, Scope, Send

POR_DEFECTO = b"no-store"


class CacheControlPorDefecto:
    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                cabeceras = list(mensaje.get("headers", []))
                if not any(nombre.lower() == b"cache-control" for nombre, _ in cabeceras):
                    cabeceras.append((b"cache-control", POR_DEFECTO))
                    mensaje["headers"] = cabeceras
            await send(mensaje)

        await self._app(scope, receive, enviar)
