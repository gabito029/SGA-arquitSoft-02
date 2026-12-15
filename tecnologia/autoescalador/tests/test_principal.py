"""T037 de 006 — Bucle del autoescalador con dobles de Docker (FR-026: si falla, nada cambia)."""

import io
import json
import subprocess

from autoescalador.configuracion import cargar
from autoescalador.docker_cli import ErrorDocker, EscaladorCompose, MedidorDocker
from autoescalador.principal import Autoescalador
from autoescalador.registro import Registro


class Medidor:
    def __init__(self, replicas=2, cpu=80.0, falla=False):
        self.n, self.cpu_valor, self.falla = replicas, cpu, falla

    def replicas(self):
        if self.falla:
            raise ErrorDocker("sin conexión con el proxy")
        return [f"sga-api-{i}" for i in range(1, self.n + 1)]

    def cpu(self, nombres):
        return {n: self.cpu_valor for n in nombres}


class Escalador:
    def __init__(self, medidor, falla=False):
        self.medidor, self.falla, self.pedidos = medidor, falla, []

    def escalar(self, replicas):
        self.pedidos.append(replicas)
        if self.falla:
            raise ErrorDocker("compose: 403 Forbidden")
        self.medidor.n = replicas


def armar(medidor, escalador, entorno=None):
    salida = io.StringIO()
    reloj = iter(range(0, 10_000, 15))
    auto = Autoescalador(
        cargar(entorno or {}), medidor, escalador, Registro(None, salida), reloj=lambda: next(reloj)
    )
    return auto, salida


def lineas(salida):
    return [json.loads(x) for x in salida.getvalue().splitlines()]


def test_sube_por_cpu_y_registra_la_decision():
    m = Medidor(cpu=90)
    e = Escalador(m)
    auto, salida = armar(m, e)
    for _ in range(4):
        auto.ciclo()
    assert e.pedidos == [3]
    registro = lineas(salida)
    assert registro[0]["accion"] == "LATIDO"
    assert registro[-1]["accion"] == "SUBIR"
    assert (registro[-1]["replicas_antes"], registro[-1]["replicas_despues"]) == (2, 3)


def test_si_compose_falla_registra_el_error_y_las_replicas_no_cambian():
    m = Medidor(cpu=90)
    e = Escalador(m, falla=True)
    auto, salida = armar(m, e)
    for _ in range(4):
        auto.ciclo()
    ultima = lineas(salida)[-1]
    assert ultima["accion"] == "ERROR_ESCALADO"
    assert ultima["replicas_antes"] == ultima["replicas_despues"] == 2
    assert "403" in ultima["motivo"]
    assert m.n == 2


def test_si_no_puede_medir_registra_sin_metricas():
    m = Medidor(falla=True)
    auto, salida = armar(m, Escalador(m))
    auto.ciclo()
    assert lineas(salida)[-1]["accion"] == "SIN_METRICAS"


def test_al_arrancar_con_una_replica_sube_al_minimo():
    m = Medidor(replicas=1, cpu=10)
    e = Escalador(m)
    auto, _ = armar(m, e)
    auto.ciclo()
    assert e.pedidos == [2]


def test_desactivado_solo_registra_el_latido():
    m = Medidor(cpu=95)
    e = Escalador(m)
    auto, salida = armar(m, e, {"AUTOESCALADO_ACTIVO": "false"})
    for _ in range(10):
        auto.ciclo()
    assert e.pedidos == []
    assert [x["accion"] for x in lineas(salida)] == ["LATIDO"]


def _fijo(salida: str, codigo: int = 0, inspect: str = ""):
    comandos = []

    def ejecutor(comando):
        comandos.append(list(comando))
        texto = inspect if comando[1] == "inspect" else salida
        return subprocess.CompletedProcess(comando, codigo, texto, "error de docker")

    return ejecutor, comandos


def test_medidor_docker_lee_replicas_y_cpu():
    ejecutor, comandos = _fijo("sga-api-2\nsga-api-1\n")
    medidor = MedidorDocker("sga", "api", ejecutor)
    assert medidor.replicas() == ["sga-api-1", "sga-api-2"]
    assert "label=com.docker.compose.service=api" in comandos[0]

    # docker stats da el % de un núcleo: con límite de 0.5 CPU, 40 % es el 80 % de su límite.
    ejecutor, _ = _fijo(
        '{"Name":"sga-api-1","CPUPerc":"75.50%"}\n{"Name":"sga-api-2","CPUPerc":"40.00%"}\n',
        inspect="/sga-api-1 0\n/sga-api-2 500000000\n",
    )
    assert MedidorDocker("sga", "api", ejecutor).cpu(["sga-api-1", "sga-api-2"]) == {
        "sga-api-1": 75.5,
        "sga-api-2": 80.0,
    }


def test_escalador_compose_arma_el_comando_y_propaga_errores():
    ejecutor, comandos = _fijo("")
    escalador = EscaladorCompose(
        "sga", "/opt/sga/tecnologia", "docker-compose.despliegue.yml", "api", ejecutor
    )
    escalador.escalar(3)
    assert comandos[0][:2] == ["docker", "compose"]
    assert comandos[0][-1] == "api"
    assert {"--no-build", "--no-deps", "--no-recreate"} <= set(comandos[0])
    assert comandos[0][-3:-1] == ["--scale", "api=3"]
    assert "/opt/sga/tecnologia/docker-compose.despliegue.yml" in comandos[0]

    ejecutor, _ = _fijo("", codigo=1)
    try:
        EscaladorCompose("sga", "/d", "c.yml", "api", ejecutor).escalar(3)
    except ErrorDocker as error:
        assert "error de docker" in str(error)
    else:
        raise AssertionError("debió fallar")
