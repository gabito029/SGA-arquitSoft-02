# Limpieza de los datos de prueba en producción (T041), 2026-12-02 (hora de Perú)

Pedida por la autora antes de la presentación. Antes de borrar se confirmó que la evidencia de EQ-04,
EQ-06, EQ-09 y el estrés (12 archivos) está en `main` en GitHub.

| | Antes | Después |
|---|---|---|
| Solicitudes | 14 169 (14 167 BORRADOR, 1 CONFIRMADA y 1 PENDIENTE_VB_UNIDAD), todas del 2026-12-01: k6 y la prueba E2E | 0 |
| PDF en `sga_documentos` | 1 | 0 |
| Usuarios, ítems y filas de stock (seeds) | 15 usuarios | 15, 14 y 14 |
| Migración | 0004 | 0004 |

1. Respaldo en el servidor, en `/home/ubuntu/respaldo-sga-antes-limpieza/` (solo lo lee `ubuntu`):
   `sga.dump` (`pg_dump -Fc`) y `documentos.tgz`.
2. Se quitaron los contenedores `api`, `db` y `cache`, y **solo** los volúmenes `sga_datos_db` y
   `sga_documentos`. Redis se recreó porque guardaba el catálogo anterior.
3. Se levantó primero 1 instancia de la API, para que las migraciones y los seeds no corrieran dos
   veces a la vez, y luego las 2. Los 6 contenedores quedaron en `healthy`.
4. `.env`, `sga.crt` y `sga.key` (misma huella) y el volumen `sga_datos_monitoreo` no cambiaron.
5. Desde Internet: `/health` respondió `{"estado":"OK","base_datos":"OK"}` y la bandeja de
   `oficial.bim11`, `{"items":[],"total":0,"page":1,"size":20}`.

Uptime Kuma puede mostrar una caída breve a esa hora: fue esta limpieza, no una falla.

Los PDF descargados antes de la limpieza ya no se pueden verificar, porque su registro se borró.
