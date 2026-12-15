# EQ-09: prueba del autoescalador (incremento 006, SC-008)

## Resultado

**SC-008 no se pudo demostrar en producción: no cumple, y tampoco falla.** La carga de esta prueba
llevó el CPU de la API a un **14 %** (máximo 16,8 %), muy por debajo del umbral de subida de 70 %,
así que el autoescalador no tenía motivo para subir. Las réplicas se quedaron en 2 toda la prueba.
Las decisiones que tomó fueron las correctas: mantener el mínimo cada 5 minutos. Ver
[Qué falta para demostrar SC-008](#qué-falta-para-demostrar-sc-008).

| Criterio (SC-008) | Esperado | Medido | Cumple |
|---|---|---|---|
| Subir a 4 réplicas con carga sostenida | en ≤ 5 min | No subió: CPU de 14 % frente al umbral de 70 % | No demostrado |
| Volver a 2 réplicas sin carga | en ≤ 15 min | No hubo nada que bajar: siguió en 2, el mínimo | No demostrado |
| No crear datos en producción | 0 filas nuevas | 0 filas nuevas | Sí |
| Errores HTTP durante la prueba | < 1 % | 0 de 14 066 (0 %) | Sí |

## Método

- **Fecha:** 2026-12-15, de 20:03:53 a 20:25:56 UTC (22 min).
- **Servidor:** producción, con 2 vCPU y 3,8 GB de RAM; no se cambió el tipo de instancia. La API
  corre con un límite de 1 CPU por réplica (`API_CPUS`).
- **Commit desplegado:** `2fd3c97`.
- **Carga:** `tecnologia/pruebas/autoescalado/linea-de-tiempo.sh` con `CARGA=lectura`, que corre
  `k6/eq09_autoescalado.js`. Solo lee: la bandeja (50 %), el detalle de una solicitud que ya existe
  (25 %) y el panel del almacenero (25 %). k6 corrió desde un equipo externo contra
  `https://sga.bluescreen404.me`, con unos 0,65 s de ida y vuelta.
- **Tramos:**

  | Tramo | Desde | Hasta | Usuarios virtuales |
  |---|---|---|---|
  | Calentamiento | 0 min | 2 min | 10 |
  | Subida | 2 min | 6 min | 60, en 30 s |
  | Bajada | 6 min | 22 min | 2 |

- **Muestreo del servidor:** cada 10 s, desde una sesión SSH, se guardó el número de réplicas y el
  CPU de cada réplica con `docker stats` (archivo `produccion-muestras-servidor.csv`).
- **Decisiones del autoescalador:** salen de los logs del contenedor `sga-autoescalador-1`.
- **Comprobación de que no se crearon datos:** se contaron las filas antes y después de la prueba
  en `requerimiento`, `registro_auditoria`, `historial_requerimiento` y `movimiento`. Las dos veces
  dio 5, 23, 21 y 14.

## Umbrales del autoescalador

Son los valores por defecto de `docker-compose.despliegue.yml`; el `.env` del servidor no los
cambia.

- **Intervalo de medición:** 15 s.
- **Subir una réplica:** si el CPU promedio pasa de **70 %** durante **60 s**.
- **Bajar una réplica:** si el CPU promedio queda bajo **30 %** durante **300 s**.
- **Réplicas:** mínimo 2 y máximo 4.

## p95 por tramo (k6)

| Tramo | p95 | Peticiones/s |
|---|---|---|
| Calentamiento | 335,0 ms | ~8 |
| Subida | 335,1 ms | ~47 |
| Bajada | 320,0 ms | ~2 |
| **Total** | **333,1 ms** | 10,6 de promedio; 14 066 peticiones, 0 % de errores |

La mayor parte del p95 es la red entre el equipo que generó la carga y el servidor; el mínimo fue
de 135 ms. En la prueba local con la misma mezcla, el p95 fue de 40 a 55 ms.

## Decisiones del autoescalador

Están en `autoescalador-log.jsonl`. La hora es la del servidor (UTC−5).

| Fecha | Acción | CPU promedio | Réplicas antes → después | Contexto |
|---|---|---|---|---|
| 14:57:41 | LATIDO | 62,7 % | 1 → 1 | Despliegue de `2fd3c97`, antes de la prueba |
| 14:57:42 | SUBIR | 62,7 % | 1 → 2 | "hay 1 réplicas y el mínimo es 2" (durante el despliegue) |
| 15:02:42 | MANTENER_EN_MINIMO | 0,1 % | 2 → 2 | Antes de la prueba |
| 15:07:42 | MANTENER_EN_MINIMO | 13,7 % | 2 → 2 | Prueba, tramo de subida (s 229) |
| 15:12:42 | MANTENER_EN_MINIMO | 0,9 % | 2 → 2 | Prueba, tramo de bajada |
| 15:17:42 | MANTENER_EN_MINIMO | 0,8 % | 2 → 2 | Prueba, tramo de bajada |
| 15:22:42 | MANTENER_EN_MINIMO | 0,7 % | 2 → 2 | Prueba, tramo de bajada |

Las líneas LATIDO de 15:02 a 15:22 repiten los mismos valores y están en el archivo.

## Archivos

| Archivo | Contenido |
|---|---|
| `produccion-replicas-cpu-carga.png` | Gráfico de réplicas, CPU y peticiones por segundo de k6 en el tiempo. Son tres paneles con el mismo eje de tiempo |
| `produccion-muestras-servidor.csv` | Muestras cada 10 s: minuto, réplicas y CPU promedio de la API |
| `linea-de-tiempo.csv` | Decisiones del autoescalador durante la prueba, con su segundo y su tramo |
| `decisiones.jsonl` | Las mismas decisiones, completas |
| `autoescalador-log.jsonl` | El log completo del autoescalador desde el despliegue |
| `resumen.json` | Resumen de `linea-de-tiempo.sh`: p95 por tramo, errores y cambios de réplicas |
| `k6.json`, `k6-produccion.txt` | Resumen de k6 |
| `k6-constante-{2,4}-replicas.*` | Prueba local de SC-009: 40 VU durante 5 min, con 2 y con 4 réplicas |

El gráfico se regenera con:

```
python tecnologia/pruebas/autoescalado/graficar.py <muestras.csv> <k6-serie.csv.gz> <inicio> <salida.png> <serie.csv>
```

Para eso k6 tiene que correr con `K6_OUT=csv=<k6-serie.csv.gz>`.

## Qué falta para demostrar SC-008

El comportamiento del autoescalador está verificado en local (T041): sube de 2 a 4 réplicas con el
CPU alto y vuelve a 2 en reposo. En producción, esta carga solo de lectura, generada desde un único
equipo externo, no alcanza el umbral. Cada usuario virtual hace menos de una petición por segundo,
por la latencia de la red y la pausa entre iteraciones, y las lecturas cuestan poco CPU.

Hay tres formas de demostrarlo sin cambiar el tipo de instancia ni crear datos:

1. Volver a correr la prueba con muchos más usuarios virtuales en el tramo de subida (300 o más), o
   desde un equipo más cercano al servidor.
2. Hacer una corrida de prueba con umbrales más bajos (por ejemplo `UMBRAL_SUBIDA=10` y
   `UMBRAL_BAJADA=5` en el `.env`) y volver después a los valores de producción.
3. Generar la carga desde el propio servidor. Esto tiene un costo: k6 consumiría parte de los
   2 vCPU y alteraría la medición.
