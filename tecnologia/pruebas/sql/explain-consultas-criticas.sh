#!/usr/bin/env bash
# EXPLAIN (ANALYZE, BUFFERS) de las consultas críticas del SGA, con y sin los índices de la
# migración 0004 (docs-sprint2/BD-y-cache.md; incremento 003).
#
# Todo ocurre en UNA transacción que termina en ROLLBACK: se agregan 10 000 solicitudes ficticias
# de BIM-11 (para que el volumen se note), se mide con los índices, se eliminan los tres índices de
# 0004 dentro de la transacción, se mide de nuevo y se revierte todo. La base queda como estaba.
# Las consultas son el SQL equivalente al que genera SQLAlchemy en los repositorios.
#
# Uso, desde tecnologia/ con Docker Compose levantado:
#   bash pruebas/sql/explain-consultas-criticas.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
SALIDA=../evidencias/EQ-04/explain-003
mkdir -p "$SALIDA"
PGUSER_="$(grep '^POSTGRES_USER=' .env | cut -d= -f2- | tr -d '\r')"; PGUSER_="${PGUSER_:-sga}"
PGDB_="$(grep '^POSTGRES_DB=' .env | cut -d= -f2- | tr -d '\r')"; PGDB_="${PGDB_:-sga}"

docker compose exec -T db psql -v ON_ERROR_STOP=1 -U "$PGUSER_" -d "$PGDB_" -X -q <<'SQL' > "$SALIDA/explain-consultas-criticas.txt"
\pset pager off
BEGIN;
SELECT id AS unidad FROM organo WHERE codigo = 'BIM-11' \gset
SELECT id AS division FROM organo WHERE codigo = '1DE' \gset
SELECT id AS almacen FROM almacen WHERE categoria = 'INTENDENCIA' \gset
SELECT id AS creador FROM usuario WHERE usuario = 'oficial.bim11' \gset
SELECT id AS item FROM item WHERE codigo = 'INT-001' \gset

INSERT INTO requerimiento (codigo, unidad_id, gran_unidad_id, almacen_id, categoria, estado,
                           monto_total, creado_por, creado_en)
SELECT 'EXP-' || lpad(n::text, 6, '0'), :'unidad', :'division', :'almacen', 'INTENDENCIA',
       (ARRAY['PENDIENTE_VB_UNIDAD','PENDIENTE_CONFORMIDAD','PENDIENTE_APROBACION','APROBADA'])[1 + n % 4]::estado_requerimiento,
       100, :'creador', now() - n * interval '1 minute'
FROM generate_series(1, 10000) AS n;
INSERT INTO item_requerimiento (requerimiento_id, item_id, cantidad_solicitada)
SELECT id, :'item', 1 FROM requerimiento WHERE codigo LIKE 'EXP-%';
ANALYZE requerimiento;
ANALYZE item_requerimiento;
SELECT id AS detalle FROM requerimiento WHERE codigo = 'EXP-000500' \gset

\echo '############ SOLICITUDES EN LA TABLA'
SELECT count(*) AS solicitudes, count(*) FILTER (WHERE unidad_id = :'unidad') AS de_bim11 FROM requerimiento;

\echo ''
\echo '################################################################'
\echo '## DESPUÉS: con los índices de 0004 (estado actual del esquema)'
\echo '################################################################'
\echo '=== 1. Bandeja paginada de la unidad (oficial de logística), página 1'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM requerimiento WHERE unidad_id = :'unidad'
  ORDER BY creado_en DESC, id LIMIT 20 OFFSET 0;
\echo '=== 2. Bandeja de la División (sin borradores), página 1'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM requerimiento
  WHERE gran_unidad_id = :'division' AND estado <> 'BORRADOR'
  ORDER BY creado_en DESC, id LIMIT 20 OFFSET 0;
\echo '=== 3. Bandeja del almacén, página 50'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM requerimiento WHERE almacen_id = :'almacen'
  ORDER BY creado_en DESC, id LIMIT 20 OFFSET 980;
\echo '=== 4. Total de la bandeja (paginación)'
EXPLAIN (ANALYZE, BUFFERS) SELECT count(*) FROM requerimiento WHERE unidad_id = :'unidad';
\echo '=== 5. Detalle: la solicitud, sus ítems y su línea de tiempo'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM requerimiento WHERE id = :'detalle';
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM item_requerimiento WHERE requerimiento_id = :'detalle' ORDER BY item_id;
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM historial_requerimiento WHERE requerimiento_id = :'detalle'
  ORDER BY ocurrido_en, id;
\echo '=== 6. Catálogo: ítems activos de intendencia (lo que cachea Redis)'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM item WHERE activo AND categoria = 'INTENDENCIA' ORDER BY codigo;
\echo '=== 7. Stock del almacén (pantalla de stock)'
EXPLAIN (ANALYZE, BUFFERS) SELECT item_id, cantidad FROM stock WHERE almacen_id = :'almacen'
  ORDER BY item_id LIMIT 20;
\echo '=== 8. Stock al despachar: bloqueo de la fila (ADR-003)'
EXPLAIN (ANALYZE, BUFFERS) SELECT cantidad FROM stock WHERE almacen_id = :'almacen' AND item_id = :'item' FOR UPDATE;

DROP INDEX ix_requerimiento_unidad_creado;
DROP INDEX ix_requerimiento_gran_unidad_creado;
DROP INDEX ix_requerimiento_almacen_creado;

\echo ''
\echo '################################################################'
\echo '## ANTES: sin los índices de 0004 (esquema de 001 y 002)'
\echo '################################################################'
\echo '=== 1. Bandeja paginada de la unidad (oficial de logística), página 1'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM requerimiento WHERE unidad_id = :'unidad'
  ORDER BY creado_en DESC, id LIMIT 20 OFFSET 0;
\echo '=== 2. Bandeja de la División (sin borradores), página 1'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM requerimiento
  WHERE gran_unidad_id = :'division' AND estado <> 'BORRADOR'
  ORDER BY creado_en DESC, id LIMIT 20 OFFSET 0;
\echo '=== 3. Bandeja del almacén, página 50'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM requerimiento WHERE almacen_id = :'almacen'
  ORDER BY creado_en DESC, id LIMIT 20 OFFSET 980;
\echo '=== 4. Total de la bandeja (paginación)'
EXPLAIN (ANALYZE, BUFFERS) SELECT count(*) FROM requerimiento WHERE unidad_id = :'unidad';

ROLLBACK;
\echo ''
\echo 'ROLLBACK: la base quedó como estaba (sin las 10 000 solicitudes y con los índices).'
SQL
echo "EXPLAIN guardado en $SALIDA/explain-consultas-criticas.txt"
