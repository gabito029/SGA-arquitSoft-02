# US2: despliegue continuo (T023–T026, T039)

## Workflow (T023)

`.github/workflows/cd.yml` v2 (contracts/despliegue-cd.md): se dispara cuando el CI termina en
verde en `main` (o a mano), hace checkout del commit que pasó el CI, copia
`tecnologia/despliegue/desplegar.sh` al servidor y lo ejecuta como `deploy` por SSH con
`StrictHostKeyChecking=yes` y la huella de `SSH_HUELLA_HOST`. Revisado con **actionlint 1.7.12**
(incluye shellcheck): 0 hallazgos.

Secretos cargados por la autora (2026-12-01): `SSH_HOST`, `SSH_USUARIO`, `SSH_CLAVE_PRIVADA`,
`SSH_HUELLA_HOST`. Opcionales sin definir (`SSH_PUERTO`=22, `DESPLIEGUE_DIR`=`/opt/sga`). La clave
de `deploy` se generó en el equipo de la autora y se borró de él tras cargarla en GitHub.

## Prueba del script en el servidor (T026), como `deploy`

1. Primer intento de la vuelta atrás con `DESPLIEGUE_URL_SALUD=https://localhost/no-existe`: **no
   sirvió como prueba**, porque Nginx responde 200 a cualquier ruta desconocida con el `index.html`
   de la SPA. Se repitió con un puerto sin servicio.

2. Vuelta atrás (acceptance US2-3) y despliegue normal (US2-1):

```
[desplegar 19:50:49] commit actual 56d4daf9e502 -> nuevo c38bc270f327
[desplegar 19:50:50] OK: https://localhost/health responde con c38bc270f327
== (b) vuelta atrás: HEAD antes = c38bc27
[desplegar 19:50:50] commit actual c38bc270f327 -> nuevo 56d4daf9e502
[desplegar 19:51:21] ERROR: la versión nueva no se construyó o https://localhost:9/health no respondió en 30 s; se vuelve a c38bc270f327
[desplegar 19:51:22] Vuelta atrás completada: la versión anterior responde
salida=1  HEAD después = c38bc27
{"estado":"OK","base_datos":"OK"}
== (a) despliegue normal
[desplegar 19:51:22] commit actual c38bc270f327 -> nuevo 56d4daf9e502
[desplegar 19:51:23] OK: https://localhost/health responde con 56d4daf9e502
salida=0  HEAD = 56d4daf
{"estado":"OK","base_datos":"OK"}
```

(Hora del servidor, UTC del 2026-12-01.)

## CD real tras el merge a main (T039)

Pendiente: se completa después del merge.
