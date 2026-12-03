# EQ-06 en producción: disponibilidad ante la caída de la API (T031)

Servidor `sga-produccion` (c7i-flex.large), Docker 29.10.1, 2 instancias de la API detrás de Nginx,
`restart: always` y healthcheck de `/health` (ADR-013). Uptime Kuma revisa `/health` cada 20 s
(EQ-06) con tres monitores: `SGA público` (https://sga.bluescreen404.me/health, a través de
Cloudflare), `API instancia 1` y `API instancia 2`. Fecha: 2026-12-01 (UTC).

## Resultado: ✅ cumple (< 1 minuto en las 3 repeticiones)

| Repetición | Inicio (UTC) | Segundos hasta volver a responder | Reinicios automáticos | Fallos de `/health` vía Nginx | < 60 s |
|---|---|---|---|---|---|
| 1 | 19:58:28 | 3,4 | 1 | 0 | sí |
| 2 | 20:00:02 | 4,6 | 1 | 0 | sí |
| 3 | 20:01:37 | 4,5 | 1 | 0 | sí |

Datos: [`eq06-proceso.csv`](eq06-proceso.csv). Script:
[`tecnologia/despliegue/eq06_recuperacion.sh`](../../../tecnologia/despliegue/eq06_recuperacion.sh).

- La instancia `sga-api-1` volvió a responder en **4,5 s de media** (máximo 4,6 s); Docker la
  reinició sola cada vez (`RestartCount` +1).
- Durante cada caída, `/health` a través de Nginx **nunca falló**: la otra instancia siguió
  atendiendo (ADR-012). El monitor `SGA público` registró **27 de 27 latidos UP**.

## Cómo se provocó la caída (diferencia con `docs/`)

`docs/` indica forzar la caída con `docker kill`. Se hizo así en el **primer intento** y Docker **no
reinició** el contenedor: 0 reinicios en 121 s
([`eq06-intento1-docker-kill.csv`](eq06-intento1-docker-kill.csv)). En la versión probada (29.10.1), `docker kill`
marca el contenedor como detenido a mano y la política de reinicio no se aplica (igual que
`docker stop`). Eso no es una caída inesperada, que es el estímulo de EQ-06 ("el contenedor de la
aplicación se detiene inesperadamente").

En el **segundo intento** se envió la misma señal (SIGKILL) al **proceso principal del contenedor
desde el host** (`kill -9 <PID>`). Para Docker es un fallo y aplica `restart: always`. Se cambia solo
la forma de provocar la caída; el estímulo, la condición y la medida son los de `docs/`.

## Lo que registró Uptime Kuma

Latidos exportados de las últimas 2 horas: [`uptime-kuma-latidos.json`](uptime-kuma-latidos.json).

| Monitor | Latidos | UP | DOWN | Detalle |
|---|---|---|---|---|
| SGA público | 27 | 27 | 0 | La aplicación nunca dejó de responder para los usuarios |
| API instancia 1 | 25 | 15 | 10 | 9 DOWN entre 19:54:12 y 19:57:36: el primer intento (`docker kill`, sin reinicio) hasta que se levantó a mano. 1 DOWN a las 20:01:39 (`ECONNREFUSED`): la repetición 3 |
| API instancia 2 | 27 | 27 | 0 | No se tocó |

Con un intervalo de 20 s, Uptime Kuma solo ve una caída si un chequeo coincide con ella. Las
repeticiones 1 y 2 se recuperaron en menos de 5 s, entre dos chequeos, por lo que no aparecen como
DOWN. La repetición 3 sí coincidió con uno. Por eso la medida de tiempo exacta sale del script, que
consulta la instancia cada segundo, y Uptime Kuma sirve como registro independiente de la
disponibilidad.

Panel: solo en `127.0.0.1:3001` del servidor, por túnel SSH
(`ssh -i ~/.ssh/sga-admin.pem -L 3001:127.0.0.1:3001 ubuntu@18.225.158.32` y abrir
http://localhost:3001). Usuario y contraseña en el archivo de credenciales local de la autora.
