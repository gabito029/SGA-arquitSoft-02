# EQ-09: prueba del autoescalador en producción (incremento 006, SC-008)

Hice dos corridas en producción el 2026-12-15, las dos con carga **solo de lectura**:

- la **corrida 1** (60 VU) muestra que el autoescalador **no escala sin necesidad**;
- la **corrida 2** (400 VU) lo hace **escalar y volver al mínimo**.

En ninguna se cambiaron los umbrales ni el tipo de instancia, y ninguna creó datos.

## Veredicto: SC-008 cumple (criterio redefinido)

El 2026-12-15 la autora redefinió SC-008 (ver
[spec.md, "Revisión de SC-008"](../../../specs/006-paneles-administrador/spec.md#revisión-de-sc-008-2026-12-15)).
El criterio nuevo dice: "el autoescalador sube réplicas cuando el CPU promedio supera el umbral
durante la ventana de subida, vuelve al mínimo en ≤ 15 min sin carga y no escala sin necesidad".

| Criterio (SC-008 redefinido) | Evidencia | Cumple |
|---|---|---|
| Sube réplicas cuando el CPU promedio supera el umbral durante la ventana de subida | Corrida 2: el CPU pasó de 70 % durante 60 s y subió de 2 a 3 en 3,4 min (74,6 %) | **Sí** |
| Vuelve al mínimo en ≤ 15 min sin carga | Corrida 2: de 3 a 2 en 5,2 min | **Sí** |
| No escala sin necesidad | Corrida 1: CPU de 14 % y 2 réplicas durante los 22 min | **Sí** |
| Todas las decisiones quedan registradas con CPU y réplicas | `autoescalador-log.jsonl` de cada corrida | **Sí** |
| Errores HTTP < 1 % | 0 de 14 066 y 1 de 69 107 | **Sí** |
| No crear datos en producción | 0 filas nuevas en las dos corridas | **Sí** |

**Criterio original:** "las réplicas pasan de 2 a 4 en 5 minutos como máximo y vuelven a 2 en 15
minutos como máximo". Con ese criterio no cumplía la subida a 4, por lo que se explica abajo.

## Resultado frente al criterio original de SC-008

| Criterio (SC-008) | Esperado | Corrida 1 (60 VU) | Corrida 2 (400 VU) | Cumple |
|---|---|---|---|---|
| Subir a 4 réplicas con carga sostenida | en ≤ 5 min | No subió: CPU de 14 % | Subió de 2 a 3 en **3,4 min**; nunca llegó a 4 | **No**: llega a 3, no a 4 |
| Volver a 2 réplicas sin carga | en ≤ 15 min | No hubo nada que bajar | De 3 a 2 en **5,2 min** | **Sí** |
| No escalar sin necesidad | se queda en 2 | Se quedó en 2 los 22 min | — | **Sí** |
| Errores HTTP | < 1 % | 0 de 14 066 | 1 de 69 107 (0,001 %) | **Sí** |
| No crear datos en producción | 0 filas nuevas | 0 | 0 | **Sí** |

### Por qué no llega a 4 réplicas en este servidor

El servidor tiene **2 vCPU**, y cada réplica de la API puede usar hasta 1 CPU (`API_CPUS=1.0`). La
corrida 2 muestra lo que pasa con esa capacidad:

1. **Con 2 réplicas:** el CPU promedio de la API llegó a **73 %** (máximo 78,7 %). Pasó el umbral
   de 70 % durante 60 s y el autoescalador subió a 3.
2. **Con 3 réplicas:** la misma carga se repartió y el CPU bajó a **50 %** por réplica, debajo del
   umbral. Las peticiones por segundo no aumentaron (unas 185 con 2 réplicas y unas 180 con 3) y
   la carga del sistema llegó a 19 en 2 vCPU. El servidor ya estaba saturado.
3. **Para pasar a 4:** el promedio de 3 réplicas tendría que superar 70 %, o sea 2,1 CPU en total.
   Eso es más de lo que tiene la máquina, que además comparte esos 2 vCPU con PostgreSQL, Redis y
   Nginx.

Con este tipo de instancia y `UMBRAL_SUBIDA=70`, **la cuarta réplica es inalcanzable**, sin importar
la carga. No es un defecto del autoescalador: sus decisiones fueron correctas en las dos corridas.
El techo lo pone el hardware. Más réplicas en la misma máquina tampoco darían más capacidad.

Las opciones eran tres. La autora eligió la tercera:

- una instancia con 4 vCPU o más;
- bajar `UMBRAL_SUBIDA` (por ejemplo a 45 %);
- redefinir SC-008 como "sube cuando el CPU pasa el umbral y vuelve al mínimo", que es lo que se
  demostró.

## Método (común a las dos corridas)

- **Script:** `tecnologia/pruebas/autoescalado/linea-de-tiempo.sh` con `CARGA=lectura`, que corre
  `k6/eq09_autoescalado.js`.
- **Carga:** solo lecturas. La bandeja (50 %), el detalle de una solicitud que ya existe (25 %) y
  el panel del almacenero (25 %). Cada VU hace una petición y espera 1 s.
- **Origen de la carga:** k6 corrió desde un equipo externo contra `https://sga.bluescreen404.me`,
  con unos 0,65 s de ida y vuelta.
- **Servidor:** producción, con 2 vCPU y 3,8 GB de RAM, en el commit `2fd3c97` (corrida 1) y
  `e366e8d` (corrida 2). Los dos tienen el mismo código de la aplicación.
- **Muestreo:** cada 10 s, por SSH, el número de réplicas y el CPU de cada réplica con
  `docker stats` (`produccion-muestras-servidor.csv`).
- **Decisiones:** salen del log del contenedor `sga-autoescalador-1` (`autoescalador-log.jsonl`).
- **Comprobación de que no se crearon datos:** antes y después de cada corrida se contaron las filas
  de `requerimiento`, `registro_auditoria`, `historial_requerimiento` y `movimiento`. Las cuatro
  veces dio 5, 23, 21 y 14.
- **Umbrales del autoescalador:** son los valores por defecto de `docker-compose.despliegue.yml`,
  que el `.env` no cambia.
  - Intervalo de medición: 15 s.
  - Subir: CPU promedio sobre **70 %** durante **60 s**.
  - Bajar: CPU promedio bajo **30 %** durante **300 s**.
  - Réplicas: mínimo 2 y máximo 4.

## Corrida 1: 60 VU, no escala sin necesidad

Carpeta [`corrida-1-60vu/`](corrida-1-60vu/). Hora: 20:03:53 a 20:25:56 UTC.

| Tramo | Duración | VU | Peticiones/s | p95 |
|---|---|---|---|---|
| Calentamiento | 2 min | 10 | ~8 | 335,0 ms |
| Subida | 4 min | 60 | ~47 | 335,1 ms |
| Bajada | 16 min | 2 | ~2 | 320,0 ms |

- El CPU de la API llegó al **14 %** (máximo 16,8 %).
- El autoescalador decidió `MANTENER_EN_MINIMO` cada 5 min y las réplicas siguieron en 2.
- Hubo 14 066 peticiones y 0 errores.
- El p95 es casi todo red: la petición más rápida tardó 135 ms. En local, con la misma mezcla, el
  p95 fue de 40 a 55 ms.

![Corrida 1](corrida-1-60vu/produccion-replicas-cpu-carga.png)

## Corrida 2: 400 VU, escala y vuelve

Carpeta [`corrida-2-400vu/`](corrida-2-400vu/). Hora: 21:18:49 a 21:43:49 UTC.

| Tramo | Duración | VU | Peticiones/s | p95 |
|---|---|---|---|---|
| Calentamiento | 2 min | 10 | ~9 | 183 ms |
| Subida | 6 min (5,5 min sostenidos) | 400 | ~185 | 1,66 s |
| Bajada | 17 min | 0 (30 s de rampa) | 0 | 1,48 s (solo la rampa) |

Decisiones del autoescalador (hora del servidor, UTC−5; el segundo se cuenta desde el inicio):

| Hora | Segundo | Acción | CPU promedio | Réplicas | Motivo |
|---|---|---|---|---|---|
| 16:24:13 | 324 | SUBIR | 74,6 % | 2 → 3 | CPU > 70 % durante 60 s |
| 16:31:58 | 789 | BAJAR | 0,1 % | 3 → 2 | CPU < 30 % durante 300 s |
| 16:36:57 | 1088 | MANTENER_EN_MINIMO | 0,1 % | 2 → 2 | CPU < 30 % durante 300 s |
| 16:41:57 | 1388 | MANTENER_EN_MINIMO | 0,1 % | 2 → 2 | CPU < 30 % durante 300 s |

- **Subida:** la carga empezó en el segundo 120 y la tercera réplica entró en el 324 (204 s, o sea
  3,4 min).
- **Bajada:** la carga alta terminó en el segundo 480 y la réplica se quitó en el 789 (309 s, o sea
  5,2 min). Eso son los 300 s de ventana más el intervalo de medición.
- **Errores:** 1 de 69 107 peticiones (0,001 %), un `GET` del detalle durante la subida. El tiempo
  máximo de respuesta fue de 18 s.
- **p95 en la subida:** 1,66 s, con el servidor saturado. El umbral de la prueba era 5 s.

![Corrida 2](corrida-2-400vu/produccion-replicas-cpu-carga.png)

Notas sobre la corrida 2:

- **Corte de seguridad:** `corte_seguridad.py` vigiló la tasa de errores en ventanas de 10 s.
  Estaba preparado para detener k6 por su API REST si pasaba del 5 % durante un minuto. **No se
  activó** (`corte-seguridad.log`).
- **Fin de k6:** k6 termina un escenario cuando las etapas que quedan tienen 0 VU, así que se
  detuvo a los 8,5 min, al llegar a 0. El servidor quedó sin carga los 17 min de la bajada, y la
  línea de tiempo y el muestreo cubren los 25 min completos.
- **Picos en el minuto 14 a 17:** el CPU tuvo picos breves de hasta 23 % sin carga de k6. Es
  tráfico ajeno a la prueba o tareas de los contenedores, y quedó debajo del umbral de bajada.

## Archivos

Cada carpeta de corrida tiene:

| Archivo | Contenido |
|---|---|
| `produccion-replicas-cpu-carga.png` | Gráfico de réplicas, CPU y peticiones por segundo de k6. Son tres paneles con el mismo eje de tiempo |
| `produccion-muestras-servidor.csv` | Muestras cada 10 s: minuto, réplicas y CPU promedio de la API |
| `linea-de-tiempo.csv`, `decisiones.jsonl` | Decisiones del autoescalador durante la corrida, con su segundo y su tramo |
| `autoescalador-log.jsonl` | El log del autoescalador: fecha, acción, CPU y réplicas antes y después |
| `resumen.json` | p95 por tramo, errores, cambios de réplicas y tiempos frente a SC-008 |
| `k6.json`, `k6-produccion.txt` | Resumen de k6 |
| `corte-seguridad.log` | Solo en la corrida 2: el registro del corte de seguridad |

`k6-constante-{2,4}-replicas.*` es la prueba local de SC-009: 40 VU durante 5 min, con 2 y con 4
réplicas.

## Cómo repetir la corrida 2

```
K6_OUT=csv=k6-serie.csv CARGA=lectura VUS_SUBIDA=400 SUBIDA_SEG=360 VUS_BAJADA=0 BAJADA_SEG=1020 \
  BASE_URL=https://sga.bluescreen404.me CONTRASENA=... COMPOSE=true \
  bash tecnologia/pruebas/autoescalado/linea-de-tiempo.sh evidencias/EQ-09/autoescalado/corrida-N
python tecnologia/pruebas/autoescalado/corte_seguridad.py k6-serie.csv   # en otra terminal
```

Después:

1. Extraer el log del autoescalador con `docker logs`.
2. Volver a procesar con `SOLO_PROCESAR=1`, `INICIO`, `FIN` y `DECISIONES`.
3. Regenerar el gráfico con `graficar.py`, pasándole los mismos tramos por variables de entorno.
