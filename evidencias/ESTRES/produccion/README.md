# Estrés progresivo hasta 2 000 VU en producción (T034, actividad 8 del Sprint 2)

**Fecha:** 2026-12-01, de 20:18:56 a 20:35:00 UTC.

**Script:** [`k6/estres_2000.js`](../../../tecnologia/pruebas/k6/estres_2000.js), con k6 v2.4.0. La carga
sube por escalones de 50 → 200 → 500 → 1 000 → 2 000 usuarios virtuales (VU): 1 min de subida y 2 min
de meseta por escalón, más 1 min de bajada. Cada VU repite la mezcla de EQ-04 (60 % bandeja, 30 %
detalle y 10 % registro) con 1 s de pausa.

**Destino:** **https://sga.bluescreen404.me**. Las peticiones pasan por Cloudflare y llegan a Nginx,
que reparte entre 2 instancias de la API. Detrás están PostgreSQL y Redis, en una c7i-flex.large
(2 vCPU y 4 GB).

**Generador:** el equipo de la autora (16 núcleos), que no comparte recursos con el servidor. Se usó
`-e DESCARTAR_CUERPOS=1`: k6 no guarda los cuerpos de las respuestas, solo comprueba el código de
estado. Con eso, un solo equipo bastó para los 2 000 VU y no hizo falta dividir la carga en varias
corridas. Del lado del generador solo hubo 2 errores de red en toda la prueba.

**Archivos:**
- Resumen de k6: [`k6-estres-2000-produccion.json`](k6-estres-2000-produccion.json).
- Salida completa: [`k6-estres-2000-produccion-salida.txt`](k6-estres-2000-produccion-salida.txt).

## Resultado: corrida completa (960 s, 100 %) con 2 000 VU concurrentes

| Escalón (VU) | Peticiones | Peticiones/s | Mediana | p95 | p99 | Errores | p95 < 2 s y errores < 1 % |
|---|---|---|---|---|---|---|---|
| 50 | 6 324 | 35 | 172 ms | **204 ms** | 240 ms | 0 % | ✅ |
| 200 | 23 137 | 129 | 238 ms | **962 ms** | 1,78 s | 0 % | ✅ |
| 500 | 28 247 | 157 | 1,64 s | **4,03 s** | 5,73 s | 0 % | ❌ latencia |
| 1 000 | 27 342 | 152 | 3,75 s | **10,73 s** | 14,04 s | 0 % | ❌ latencia |
| 2 000 | 38 913 | 162* | 11,12 s | **15,39 s** | 19,03 s | **10,95 %** | ❌ latencia y errores |
| **Total** | **123 966** | 129 | 2,2 s | **13,48 s** | 16,7 s | **3,43 %** | — |

\* El escalón de 2 000 VU tiene 240 s, porque incluye la bajada final. Los demás tienen 180 s.

k6 terminó con el código 99 porque se superaron los umbrales. Es lo esperado en una prueba de
estrés, y `abortOnFail` está desactivado para medir todos los escalones.

## Punto de quiebre

**Por latencia, entre 200 y 500 VU, con unas 130 a 160 peticiones por segundo.**
- Con 200 VU el p95 es de 0,96 s.
- Con 500 VU el p95 sube a 4,03 s, aunque todavía sin errores.
- Desde 500 VU el rendimiento se estanca en unas 150 a 160 peticiones por segundo. Lo que sobra de
  usuarios se convierte en cola: el p95 pasa de 4 s a 15 s.

**Causa del límite de latencia: la CPU del servidor.** Los datos salen de `docker stats` cada 10 s.
- La carga media pasa de 0,5 (50 VU) a 6 u 8 desde 500 VU, y llega a 10,8 con 2 000. El servidor
  tiene 2 vCPU.
- Cada instancia de la API (1 proceso uvicorn) está entre el 60 % y el 100 % de un núcleo.
- PostgreSQL no pasa del 42 % de un núcleo. La memoria de los 6 contenedores suma como máximo 642 MiB
  (98 muestras), y el kernel no registró ningún proceso terminado por falta de memoria.

**Errores: solo con 2 000 VU** (10,95 % en ese escalón; 0 % en todos los anteriores). Los registros
de Nginx muestran 3 861 respuestas 500 y 402 respuestas 502:
- **Los 500 los genera Nginx**, no la API: `socket() failed (No file descriptors available) while
  connecting to upstream` (3 859 veces). El contenedor tiene `ulimit -n` en 1024, y con unas 2 000
  conexiones abiertas desde Cloudflare no quedan descriptores para abrir conexiones hacia la API.
- **Los 502** son conexiones que la API cortó (`Connection reset by peer`). La API también trabaja
  con `ulimit -n` 1024 y registró `Too many open files` al conectar con la base.
- Ninguna instancia se reinició durante la prueba. Al bajar la carga, `/health` respondió de
  inmediato y los 6 contenedores siguieron en `healthy`. El sistema se degrada, pero no se cae.
- Entre las 20:29 y las 20:33 UTC, Nginx registró 6 avisos `unknown process ... exited on signal 13`
  (SIGPIPE). Nginx los llama "unknown" porque no son sus workers. Lo más probable es que sean
  procesos del healthcheck (`wget`) cortados por la saturación; no se confirmó.

## Comparación con el entorno local (003)

| | 003 en el equipo de la autora | 004 en producción |
|---|---|---|
| Corrida | Interrumpida al 88 % (memoria del equipo) | **Completa** |
| Instancias de la API | 1 | 2 (ADR-012) |
| Punto de quiebre | ~80 a 100 VU (~70 peticiones/s) | **~200 a 500 VU (~150 peticiones/s)** |
| p95 por escalón | No disponible (sin resumen) | Disponible (tabla de arriba) |
| Errores | 0 | 0 hasta 1 000 VU; 10,95 % con 2 000 |

## Qué subiría el punto de quiebre (no aplicado en este incremento)

1. **Más descriptores de archivo** en `web` y `api` (`ulimits: nofile: 65535` en Compose) y más
   `worker_connections` en Nginx. Así desaparecerían los errores de 2 000 VU, aunque no la latencia.
2. **Más CPU o más procesos:** varios workers de uvicorn por instancia o una instancia con más vCPU.
   El techo actual lo marcan las 2 vCPU.
3. Cachear en Cloudflare solo lo estático, como ya se hace. Las respuestas de la API dependen del
   usuario y no se pueden cachear (`no-store`).

## Efectos secundarios

- La prueba creó 11 704 solicitudes nuevas en BORRADOR (las respuestas 201 de "registro") a nombre
  de `oficial.bim11`, con datos ficticios. Siguen en la base, porque ningún registro se borra.
- Se transfirieron unos 1,4 GB del servidor al generador a través de Cloudflare. El costo es
  despreciable frente a los créditos.
- Uptime Kuma, entre las 20:18 y las 20:36 UTC:
  - `SGA público`: 52 de 52 latidos UP.
  - `API instancia 2`: 52 de 52 latidos UP.
  - `API instancia 1`: 1 DOWN de 55, a las 20:32:31 (`read ECONNRESET`), en el pico de 2 000 VU. Es
    la misma saturación de descriptores; el proceso no se reinició.
