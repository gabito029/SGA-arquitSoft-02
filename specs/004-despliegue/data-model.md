# Data Model: Despliegue del SGA en producción (incremento 004)

Este incremento **no cambia el modelo de datos de negocio** ni las migraciones. Aquí se describen
los recursos y la configuración del despliegue, con sus reglas de validación.

## Recursos de AWS (us-east-2)

| Recurso | Atributos | Reglas |
|---|---|---|
| Par de claves `sga-admin` | tipo ed25519 o RSA; huella | La privada solo en `~/.ssh/sga-admin.pem` de la autora (permisos de solo dueño), fuera del repositorio |
| Grupo de seguridad `sga-produccion` | entrada 22/tcp (0.0.0.0/0), 80 y 443/tcp (rangos de Cloudflare IPv4 e IPv6) | Ninguna otra entrada; se revisa con `ips-cloudflare.sh` |
| Instancia `sga-produccion` | c7i-flex.large (research §2), Ubuntu 24.04 LTS amd64, 30 GB gp3, IMDSv2 obligatorio, etiqueta `Name=sga-produccion` | Una sola instancia; el volumen se cifra |
| IP elástica | asociada a la instancia | Es el destino del DNS de Cloudflare |
| Presupuesto `sga-mensual` | 40 USD/mes, costo sin descontar créditos; avisos al 50 %, 80 % y 100 % del real | Avisa al correo de la autora |

## Servidor

| Elemento | Ubicación | Reglas |
|---|---|---|
| Repositorio | `/opt/sga` (rama `main`, dueño `deploy`) | El CD lo mueve al commit desplegado |
| Configuración de producción | `/opt/sga/tecnologia/.env` (600, dueño `deploy`) | Valores nuevos y aleatorios: `POSTGRES_PASSWORD`, `JWT_SECRETO`, `CONTRASENA_DEMO`, `FIRMA_CLAVE_PRIVADA`, `FIRMA_CLAVE_ID`; mismas claves que `.env.example`; nunca se versiona ni se imprime |
| Certificado de origen | `/opt/sga/tecnologia/certs/sga.crt` (644) y `sga.key` (600) | La clave se genera allí y no sale; el CSR (público) cubre `sga.bluescreen404.me` y `bluescreen404.me` |
| Usuarios | `ubuntu` (administración, clave `sga-admin`); `deploy` (CD, clave propia, grupo `docker`) | Sin contraseñas por SSH |

## Volúmenes de Docker

| Volumen | Contenido | Persistencia |
|---|---|---|
| `sga_datos_db` | PostgreSQL | Sobrevive a reinicios y despliegues |
| `sga_documentos` | PDF firmados (ADR-010) | Ídem; los PDF no se sobrescriben |
| `sga_datos_monitoreo` | Historial y configuración de Uptime Kuma | Ídem |

## Secretos del repositorio en GitHub

Ver [contracts/despliegue-cd.md](contracts/despliegue-cd.md).

## Archivo de credenciales local de la autora

`~/sga-produccion-credenciales.txt` (fuera del repositorio): `CONTRASENA_DEMO` y, cuando exista,
el usuario y la contraseña de Uptime Kuma.
