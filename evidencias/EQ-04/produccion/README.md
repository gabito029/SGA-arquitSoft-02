# EQ-04 en producción (T032)

`k6/eq04_rendimiento.js` (20 VU constantes durante 5 min; mezcla 60 % bandeja, 30 % detalle y 10 %
registro), desde el equipo de la autora contra **https://sga.bluescreen404.me** (Cloudflare → Nginx →
2 instancias de la API). Fecha: 2026-12-01. Resumen: [`k6-eq04-produccion.json`](k6-eq04-produccion.json).

| Medida | Resultado | Criterio de `docs/` |
|---|---|---|
| p95 global | **369 ms** | < 2 s ✅ |
| p95 bandeja / detalle / registro | 373 / 351 / 366 ms | < 2 s ✅ |
| Mediana | 187 ms | — |
| Errores | **0,02 %** (1 de 4 753) | < 1 % ✅ |
| Peticiones | 4 753 (15,7 por segundo) | — |

El único error fue `wsarecv: Se ha forzado la interrupción de una conexión existente por el host
remoto` en el lado del equipo generador (conexión TCP cortada en la red local o del proveedor). No
hubo respuestas 5xx.

La latencia incluye la red de la autora hasta Cloudflare y de Cloudflare a us-east-2: unos 130 ms es
el tiempo mínimo de ida y vuelta, frente a unos 10 ms en el entorno local de 003.
