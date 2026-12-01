# Contrato: workflow de despliegue continuo (`.github/workflows/cd.yml`)

> **Reemplazado en el incremento 004** por `specs/004-despliegue/contracts/despliegue-cd.md`: el CD ya
> no copia imágenes con `docker save`; ejecuta `tecnologia/despliegue/desplegar.sh` en el servidor, que
> reconstruye desde el commit que pasó el CI. Este contrato se conserva como historial de 003.

**Disparador**: `workflow_run` del workflow `CI` con `conclusion == success` en `main`, o
`workflow_dispatch` manual. Despliega el commit exacto que pasó el CI (`head_sha`).

**Secretos del repositorio** (ninguno se versiona ni se imprime):

| Secreto | Obligatorio | Uso |
|---|---|---|
| `SSH_HOST` | sí | Dirección del servidor |
| `SSH_USUARIO` | sí | Usuario con permiso para Docker |
| `SSH_CLAVE_PRIVADA` | sí | Clave privada SSH (formato OpenSSH) |
| `SSH_PUERTO` | no (22) | Puerto SSH |
| `SSH_HUELLA_HOST` | no | Línea `known_hosts` del servidor; sin ella se usa `accept-new` |
| `DESPLIEGUE_DIR` | no (`sga`, relativo al inicio del usuario) | Carpeta del servidor con el `.env` y los archivos Compose |

**Comportamiento**:

1. Siempre construye `sga-api:latest` y `sga-web:latest`.
2. Si falta algún secreto obligatorio: aviso `::notice::` con los **nombres** que faltan, paso de
   despliegue omitido, workflow en verde.
3. Si están todos: copia las imágenes (`docker save | gzip | ssh docker load`) y el archivo
   `docker-compose.despliegue.yml`, ejecuta `docker compose -f docker-compose.despliegue.yml up -d
   --no-build --remove-orphans` y verifica `https://localhost/health` en el servidor. Antes de
   cargar, las imágenes vigentes se etiquetan `:anterior`; si `/health` no responde en 60 s, se
   restauran y se levantan de nuevo, y el workflow termina en rojo.

**Requisitos del servidor**: Docker con el plugin Compose, el `.env` creado por la autora en
`DESPLIEGUE_DIR` (mismas variables que `.env.example`) y, opcionalmente, `certs/sga.crt` y
`certs/sga.key`.
