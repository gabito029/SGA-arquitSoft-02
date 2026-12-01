# Contrato: workflow de despliegue continuo v2 (`.github/workflows/cd.yml`)

Reemplaza al contrato de `specs/003-calidad-final/contracts/despliegue-cd.md` (research §5).

**Disparador**: `workflow_run` del workflow `CI` con `conclusion == success` en `main`, o
`workflow_dispatch`. Despliega el commit exacto que pasó el CI (`head_sha`, o `github.sha` a mano).
`concurrency: despliegue`, sin cancelar en curso.

**Secretos del repositorio** (ninguno se versiona ni se imprime):

| Secreto | Obligatorio | Valor |
|---|---|---|
| `SSH_HOST` | sí | IP elástica del servidor |
| `SSH_USUARIO` | sí | `deploy` |
| `SSH_CLAVE_PRIVADA` | sí | Clave privada OpenSSH exclusiva del usuario `deploy` |
| `SSH_HUELLA_HOST` | sí | Líneas `known_hosts` del servidor (`ssh-keyscan` verificado contra la consola) |
| `SSH_PUERTO` | no (22) | Puerto SSH |
| `DESPLIEGUE_DIR` | no (`/opt/sga`) | Raíz del repositorio en el servidor |

**Comportamiento**:

1. Si falta un secreto obligatorio: `::notice::` con los **nombres** que faltan, sin desplegar, en
   verde (como en 003).
2. Si están todos: `ssh deploy@SSH_HOST "bash DESPLIEGUE_DIR/tecnologia/despliegue/desplegar.sh <sha>"`
   con `StrictHostKeyChecking=yes`. El script del servidor (ver abajo) devuelve 0 si `/health`
   responde y ≠ 0 si tuvo que volver atrás.
3. Resumen en `GITHUB_STEP_SUMMARY` con el commit desplegado y el resultado.

**`tecnologia/despliegue/desplegar.sh <sha>`** (en el servidor, como `deploy`):

1. Verifica que existan `tecnologia/.env` y `tecnologia/certs/sga.crt`/`sga.key`.
2. Guarda el commit actual; `git fetch --prune origin` y `git checkout --detach <sha>` (falla si
   el árbol tiene cambios locales).
3. `docker compose -f docker-compose.despliegue.yml up -d --build --remove-orphans`.
4. Espera hasta 120 s a que `https://localhost/health` responda 200 (la URL se puede cambiar con
   `DESPLIEGUE_URL_SALUD`, solo para probar la vuelta atrás).
5. Si no responde: `git checkout --detach <anterior>`, reconstruye y levanta, y sale con 1.
6. `docker image prune -f` al terminar bien.
