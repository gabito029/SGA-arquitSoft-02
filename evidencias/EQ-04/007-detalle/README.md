# EQ-04 del incremento 007: detalle y envío con el detector (SC-004, T031)

`tecnologia/pruebas/k6/eq04_007_detalle.js` (20 VU constantes durante 5 min: registro, envío y
detalle de la solicitud), en **local** (Docker Compose en Windows 11). Fecha: 2026-12-16.
Salida de k6: [`k6-salida.txt`](k6-salida.txt).

| Medida | Resultado | Criterio SC-004 |
|---|---|---|
| p95 global | **343,6 ms** | < 2 s ✅ |
| p95 detalle | 136,52 ms | < 2 s ✅ |
| p95 envío | 232,17 ms | < 2 s ✅ |
| Errores | **0 %** (0 de 7 497 peticiones) | < 1 % ✅ |

**Resultado: cumple SC-004.**

El resumen JSON (`k6-resumen.json`) no se guardó porque la carpeta no existía al ejecutar k6; la
salida de consola está completa en `k6-salida.txt`. El `.gitkeep` mantiene la carpeta en el
repositorio para las siguientes corridas.
