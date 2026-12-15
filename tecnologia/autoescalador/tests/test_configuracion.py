"""T034 de 006 — Configuración por entorno (data-model.md §7)."""

import pytest

from autoescalador.configuracion import ConfiguracionInvalida, cargar


def test_valores_por_defecto():
    c = cargar({})
    p = c.politica
    assert c.activo is True
    assert (p.intervalo_segundos, p.umbral_subida, p.umbral_bajada) == (15, 70, 30)
    assert (p.ventana_subida_segundos, p.ventana_bajada_segundos) == (60, 300)
    assert (p.replicas_min, p.replicas_max) == (2, 4)
    assert (c.proyecto_dir, c.proyecto_nombre) == ("/opt/sga/tecnologia", "sga")
    assert c.compose_archivo == "docker-compose.despliegue.yml"


def test_lee_las_variables():
    c = cargar(
        {
            "AUTOESCALADO_ACTIVO": "false",
            "INTERVALO_SEGUNDOS": "5",
            "UMBRAL_SUBIDA": "60",
            "UMBRAL_BAJADA": "20",
            "VENTANA_SUBIDA_SEGUNDOS": "10",
            "VENTANA_BAJADA_SEGUNDOS": "30",
            "REPLICAS_MIN": "1",
            "REPLICAS_MAX": "3",
        }
    )
    assert c.activo is False
    assert c.politica.muestras_subida == 2
    assert c.politica.muestras_bajada == 6
    assert (c.politica.replicas_min, c.politica.replicas_max) == (1, 3)


@pytest.mark.parametrize(
    ("entorno", "texto"),
    [
        ({"INTERVALO_SEGUNDOS": "2"}, "al menos 5"),
        ({"INTERVALO_SEGUNDOS": "quince"}, "entero"),
        ({"UMBRAL_SUBIDA": "30", "UMBRAL_BAJADA": "70"}, "UMBRAL_BAJADA"),
        ({"UMBRAL_SUBIDA": "120"}, "<= 100"),
        ({"UMBRAL_BAJADA": "0"}, "0 < UMBRAL_BAJADA"),
        ({"VENTANA_SUBIDA_SEGUNDOS": "50"}, "múltiplo"),
        ({"VENTANA_BAJADA_SEGUNDOS": "10"}, "múltiplo"),
        ({"REPLICAS_MIN": "0"}, "REPLICAS_MIN"),
        ({"REPLICAS_MIN": "5", "REPLICAS_MAX": "4"}, "REPLICAS_MAX"),
        ({"AUTOESCALADO_ACTIVO": "quizas"}, "true o false"),
    ],
)
def test_configuracion_invalida_da_un_error_claro(entorno, texto):
    with pytest.raises(ConfiguracionInvalida, match=texto):
        cargar(entorno)
