#!/bin/sh
# Arranque del contenedor api: migraciones y seeds (ambos idempotentes) y luego el comando.
# CARGAR_SEEDS=false omite los datos de prueba ficticios (RC13).
set -e

echo "Aplicando migraciones (alembic upgrade head)..."
alembic upgrade head

if [ "${CARGAR_SEEDS:-true}" = "true" ]; then
    echo "Cargando datos de prueba (seeds)..."
    python -m seeds.cargar
    # Detector de pedidos inusuales (007): entrena solo si aún no hay un modelo válido en el
    # volumen modelos_ia. Si falla, la API arranca igual, sin avisos (FR-007).
    echo "Preparando el modelo del detector de pedidos inusuales..."
    python -m app.modules.rules.entrenar --si-no-existe \
        || echo "Aviso: no se pudo entrenar el detector; la API sigue sin avisos."
fi

exec "$@"
