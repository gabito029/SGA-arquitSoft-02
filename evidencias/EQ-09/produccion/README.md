# EQ-09 en producción (T033)

`k6/eq09_escalabilidad.js` (40 VU constantes durante 5 min, misma mezcla que EQ-04), desde el equipo
de la autora contra **https://sga.bluescreen404.me**. Primero con 1 instancia de la API
(`docker compose ... up -d --no-build --scale api=1`) y luego con 2 (`--scale api=2`, la
configuración permanente, ADR-012). Fecha: 2026-12-01.

| Medida | 1 instancia | 2 instancias | Criterio de `docs/` (2 instancias) |
|---|---|---|---|
| p95 | **213 ms** | **194 ms** | < 2 s ✅ |
| Mediana | 169 ms | 169 ms | — |
| Máximo | 1,77 s | 0,77 s | — |
| Errores | 0 % (0 de 10 196) | 0 % (0 de 10 249) | < 1 % ✅ |
| Peticiones por segundo | 33,7 | 33,9 | — |

Resúmenes: [`k6-eq09-produccion-1-instancia.json`](k6-eq09-produccion-1-instancia.json) y
[`k6-eq09-produccion-2-instancias.json`](k6-eq09-produccion-2-instancias.json).

Con 40 usuarios, una sola instancia ya responde holgada: la mayor parte de la latencia es la red
(unos 130 ms de ida y vuelta). La segunda instancia baja el p95 un 9 % y, sobre todo, el máximo
(de 1,77 s a 0,77 s), porque reparte los picos. La diferencia de verdad aparece con más carga (ver
el estrés en `evidencias/ESTRES/produccion/`).

Mientras hubo 1 sola instancia, el monitor `API instancia 2` de Uptime Kuma marcó DOWN. Era lo
esperado.
