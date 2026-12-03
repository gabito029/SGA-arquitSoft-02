# Reinicio de los datos en producción tras el incremento 005, 2026-12-03 (hora de Perú)

1. Antes de borrar había 0 solicitudes y 16 usuarios, con la migración 0005 aplicada por el CD.
2. Respaldo en el servidor, en `/home/ubuntu/respaldo-sga-antes-005/` (solo lo lee `ubuntu`):
   `sga.dump` (leído con `pg_restore -l`) y `documentos.tgz`.
3. Se quitaron los contenedores `api` y `db`, y **solo** los volúmenes `sga_datos_db` y
   `sga_documentos`. Se levantó 1 instancia de la API y luego la segunda.
4. Resultado: migraciones 0001 a 0005, 16 usuarios (con `jlog.cologe`), 14 filas de stock y 0
   solicitudes. Los 6 contenedores quedaron en `healthy`.
5. `.env` y los certificados conservan su huella. Uptime Kuma y Redis no se tocaron.
6. La verificación desde Internet dejó 2 solicitudes en APROBADA: una de material de guerra con las
   cuatro firmas y una de intendencia con la aprobación automática.

Uptime Kuma puede mostrar una caída breve a esa hora: fue este reinicio, no una falla.
