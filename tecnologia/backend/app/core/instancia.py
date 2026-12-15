"""Cabecera ``X-Instancia`` (incremento 006, US5; contracts/operacion.md §4).

Toda respuesta de la API dice qué réplica la atendió: el hostname del contenedor, que en Docker es
su id corto (aleatorio). Sirve para ver el balanceo entre réplicas sin exponer IP ni datos del
servidor. Middleware ASGI puro: no toca el cuerpo ni las respuestas en streaming (los PDF).
"""

import socket

from starlette.types import ASGIApp, Message, Receive, Scope, Send

CABECERA = b"x-instancia"


class CabeceraInstancia:
    def __init__(self, app: ASGIApp, instancia: str | None = None) -> None:
        self._app = app
        self._valor = (instancia or socket.gethostname()).encode("latin-1", "replace")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                cabeceras = [(k, v) for k, v in mensaje.get("headers", []) if k.lower() != CABECERA]
                cabeceras.append((CABECERA, self._valor))
                mensaje["headers"] = cabeceras
            await send(mensaje)

        await self._app(scope, receive, enviar)
