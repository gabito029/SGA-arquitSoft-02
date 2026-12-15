"""T057 y T098 — EQ-01: control de acceso por rol y jurisdicción (FR-002, FR-003;
data-model.md §7).

Matriz parametrizada sobre una solicitud de intendencia de BIM-11 (1.ª DE, almacén SINTE):

- Cada usuario intenta cada acción del flujo (enviar, firmar o rechazar en cada nivel,
  despachar y firmar el acta) en cada estado. Solo el actor que corresponde lo logra; el resto
  recibe 403 (rol sin permiso), 404 (fuera de su jurisdicción o aún no visible para su rol) o 409
  (no corresponde al estado actual), y la solicitud no cambia.
- Los dos caminos del incremento 005, con la misma matriz: material de guerra que espera al COLOGE
  y una solicitud de bajo riesgo con aprobación automática.
- Sin token responde 401.
- Fuera de la jurisdicción, consultar responde 404.
- Un BORRADOR solo lo ven los oficiales de logística de su unidad.
- Un usuario sin unidad o sin jurisdicción ve una bandeja vacía y recibe 404.
- Incremento 006: la matriz de contracts/api.md de los reportes y la gestión de ítems (cada
  endpoint nuevo, sin sesión y con cada rol).

Debe cumplirse en el 100 % de los casos. El resumen se guarda en ``evidencias/EQ-01/``.
"""

import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import text

from app.core.config import obtener_configuracion
from seeds.cargar import id_fijo
from tests.integracion.apoyo import (
    INTENDENCIA,
    MATERIAL_GUERRA,
    URL,
    avanzar,
    crear_en_transito,
    crear_enviada,
    cuerpo,
    despachar,
    firmar_hasta,
    item,
)

RAIZ_REPO = Path(__file__).resolve().parents[4]
EVIDENCIA = RAIZ_REPO / "evidencias" / "EQ-01" / "resumen-eq01.json"

# Usuarios de la jurisdicción de la solicitud y de fuera de ella.
PROPIOS = ["oficial.bim11", "cmdte.bim11", "jlog.1de", "jalm.sinte", "almacenero.sinte", "auditor"]
AJENOS = [
    "oficial.bim21",
    "cmdte.bim12",
    "cmdte.bim21",
    "jlog.2de",
    "jlog.cologe",  # 005: esta solicitud es de caso normal y nunca llega a su nivel
    "jalm.smge",
    "almacenero.smge",
]
USUARIOS = PROPIOS + AJENOS

# Estado inicial → cuántos niveles del conducto regular se aprueban para llegar a él
# (None: BORRADOR sin enviar; "despachada": APROBADA y despachada, EN_TRANSITO).
ESTADOS: dict[str, int | str | None] = {
    "BORRADOR": None,
    "PENDIENTE_VB_UNIDAD": 0,
    "PENDIENTE_CONFORMIDAD": 1,
    "PENDIENTE_APROBACION": 2,
    "APROBADA": 3,
    "EN_TRANSITO": "despachada",
}

MOTIVO = "Motivo de prueba EQ-01"
Accion = Callable[[object, str, dict], object]
ACCIONES: dict[str, Accion] = {
    "ENVIAR": lambda c, rid, h: c.post(f"{URL}/{rid}/enviar", headers=h),
    "FIRMAR": lambda c, rid, h: c.post(
        f"{URL}/{rid}/firmas", json={"decision": "APROBAR", "documento_revisado": True}, headers=h
    ),
    "RECHAZAR": lambda c, rid, h: c.post(
        f"{URL}/{rid}/firmas",
        json={"decision": "RECHAZAR", "motivo": MOTIVO, "documento_revisado": True},
        headers=h,
    ),
    "DESPACHAR": lambda c, rid, h: c.post(
        f"{URL}/{rid}/despacho",
        json={
            "items": [
                {"item_id": item("INT-001"), "cantidad": 10},
                {"item_id": item("INT-002"), "cantidad": 5},
            ]
        },
        headers=h,
    ),
    "FIRMAR_ACTA": lambda c, rid, h: c.post(
        f"{URL}/{rid}/acta",
        json={
            "items": [
                {"item_id": item("INT-001"), "cantidad_recibida": 10},
                {"item_id": item("INT-002"), "cantidad_recibida": 5},
            ]
        },
        headers=h,
    ),
}

# Los únicos (estado, acción, usuario) permitidos; todo lo demás debe denegarse.
PERMITIDOS = {
    ("BORRADOR", "ENVIAR", "oficial.bim11"),
    ("PENDIENTE_VB_UNIDAD", "FIRMAR", "cmdte.bim11"),
    ("PENDIENTE_VB_UNIDAD", "RECHAZAR", "cmdte.bim11"),
    ("PENDIENTE_CONFORMIDAD", "FIRMAR", "jlog.1de"),
    ("PENDIENTE_CONFORMIDAD", "RECHAZAR", "jlog.1de"),
    ("PENDIENTE_APROBACION", "FIRMAR", "jalm.sinte"),
    ("PENDIENTE_APROBACION", "RECHAZAR", "jalm.sinte"),
    ("APROBADA", "DESPACHAR", "almacenero.sinte"),
    ("EN_TRANSITO", "FIRMAR_ACTA", "oficial.bim11"),
}

# Roles que el endpoint admite (los demás reciben 403 antes de mirar la solicitud).
ROLES_ENDPOINT = {
    "ENVIAR": {"oficial"},
    "FIRMAR": {"cmdte", "jlog", "jalm"},
    "RECHAZAR": {"cmdte", "jlog", "jalm"},
    "DESPACHAR": {"almacenero"},
    "FIRMAR_ACTA": {"oficial"},
}

RESULTADOS: list[dict] = []


@pytest.fixture(scope="module", autouse=True)
def resumen():
    RESULTADOS.clear()
    yield
    if not RESULTADOS:
        return
    cumplidos = sum(1 for r in RESULTADOS if r["cumple"])
    EVIDENCIA.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCIA.write_text(
        json.dumps(
            {
                "escenario": "EQ-01 control de acceso (incrementos 001, 005, 006 y 007)",
                "generado_en": datetime.now(UTC).isoformat(timespec="seconds"),
                "casos": len(RESULTADOS),
                "cumplidos": cumplidos,
                "porcentaje": round(100 * cumplidos / len(RESULTADOS), 2),
                "por_tipo": {
                    tipo: sum(1 for r in RESULTADOS if r["tipo"] == tipo)
                    for tipo in sorted({r["tipo"] for r in RESULTADOS})
                },
                "fallidos": [r for r in RESULTADOS if not r["cumple"]],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def registrar(tipo: str, caso: str, esperado: object, obtenido: int, cumple: bool) -> None:
    RESULTADOS.append(
        {"tipo": tipo, "caso": caso, "esperado": esperado, "obtenido": obtenido, "cumple": cumple}
    )
    assert cumple, f"{caso}: se esperaba {esperado} y se obtuvo {obtenido}"


def preparar(cliente, login, estado: str) -> str:
    niveles = ESTADOS[estado]
    if niveles is None:
        creado = cliente.post(URL, json=INTENDENCIA, headers=login("oficial.bim11"))
        assert creado.status_code == 201, creado.text
        return creado.json()["id"]
    if niveles == "despachada":
        return crear_en_transito(cliente, login)
    rid = crear_enviada(cliente, login)
    avanzar(cliente, login, rid, niveles)
    return rid


def estado_actual(motor, rid: str) -> tuple[str, int]:
    with motor.connect() as conexion:
        fila = conexion.execute(
            text("SELECT estado, version FROM requerimiento WHERE id = :id"), {"id": rid}
        ).one()
    return fila.estado, fila.version


CASOS_DENEGADOS = [
    (estado, accion, usuario)
    for estado in ESTADOS
    for accion in ACCIONES
    for usuario in USUARIOS
    if (estado, accion, usuario) not in PERMITIDOS
]


@pytest.mark.parametrize(("estado", "accion", "usuario"), CASOS_DENEGADOS)
def test_accion_que_no_le_corresponde_se_deniega(cliente, login, motor, estado, accion, usuario):
    rid = preparar(cliente, login, estado)
    antes = estado_actual(motor, rid)
    respuesta = ACCIONES[accion](cliente, rid, login(usuario))

    rol_admitido = usuario.split(".")[0] in ROLES_ENDPOINT[accion]
    if not rol_admitido:
        esperado: object = 403
        cumple = respuesta.status_code == 403
    elif usuario in AJENOS:
        esperado = 404
        cumple = respuesta.status_code == 404
    else:
        esperado = [404, 409]
        cumple = respuesta.status_code in (404, 409)
    cumple = cumple and estado_actual(motor, rid) == antes
    registrar(
        "accion_denegada", f"{estado}/{accion}/{usuario}", esperado, respuesta.status_code, cumple
    )


@pytest.mark.parametrize(("estado", "accion", "usuario"), sorted(PERMITIDOS))
def test_solo_el_actor_que_corresponde_lo_logra(cliente, login, estado, accion, usuario):
    rid = preparar(cliente, login, estado)
    respuesta = ACCIONES[accion](cliente, rid, login(usuario))
    esperado = 200 if accion == "ENVIAR" else 201  # crear recursos (firma, despacho, acta)
    registrar(
        "accion_permitida",
        f"{estado}/{accion}/{usuario}",
        esperado,
        respuesta.status_code,
        respuesta.status_code == esperado,
    )


@pytest.mark.parametrize("accion", list(ACCIONES))
def test_sin_token_responde_401(cliente, login, accion):
    rid = preparar(cliente, login, "PENDIENTE_VB_UNIDAD")
    respuesta = ACCIONES[accion](cliente, rid, {})
    registrar("sin_token", accion, 401, respuesta.status_code, respuesta.status_code == 401)


@pytest.mark.parametrize("recurso", ["", "/firmas", "/verificacion", "/acta"])
def test_consultar_sin_token_responde_401(cliente, login, recurso):
    rid = preparar(cliente, login, "PENDIENTE_VB_UNIDAD")
    respuesta = cliente.get(f"{URL}/{rid}{recurso}")
    registrar(
        "sin_token", f"GET{recurso}", 401, respuesta.status_code, respuesta.status_code == 401
    )


@pytest.mark.parametrize("estado", list(ESTADOS))
@pytest.mark.parametrize("usuario", AJENOS)
def test_fuera_de_su_jurisdiccion_consultar_responde_404(cliente, login, estado, usuario):
    rid = preparar(cliente, login, estado)
    cabeceras = login(usuario)
    for recurso in ("", "/firmas", "/verificacion"):
        respuesta = cliente.get(f"{URL}/{rid}{recurso}", headers=cabeceras)
        registrar(
            "consulta_ajena",
            f"{estado}/GET{recurso}/{usuario}",
            404,
            respuesta.status_code,
            respuesta.status_code == 404,
        )
    bandeja = cliente.get(URL, headers=cabeceras).json()
    registrar(
        "bandeja_ajena",
        f"{estado}/bandeja/{usuario}",
        "sin la solicitud",
        200,
        rid not in {r["id"] for r in bandeja["items"]},
    )


@pytest.mark.parametrize("usuario", ["cmdte.bim11", "jlog.1de", "jalm.sinte", "auditor"])
def test_un_borrador_solo_lo_ve_su_oficial_de_logistica(cliente, login, usuario):
    rid = preparar(cliente, login, "BORRADOR")
    respuesta = cliente.get(f"{URL}/{rid}", headers=login(usuario))
    registrar(
        "borrador",
        f"BORRADOR/GET/{usuario}",
        404,
        respuesta.status_code,
        respuesta.status_code == 404,
    )


def test_el_oficial_de_la_unidad_si_ve_su_borrador(cliente, login):
    rid = preparar(cliente, login, "BORRADOR")
    respuesta = cliente.get(f"{URL}/{rid}", headers=login("oficial.bim11"))
    registrar(
        "borrador",
        "BORRADOR/GET/oficial.bim11",
        200,
        respuesta.status_code,
        respuesta.status_code == 200,
    )


# --- Incremento 005: autorización del COLOGE y aprobación automática ---

# Camino → (cuerpo, usuarios que la ven y por eso reciben 409 en vez de 404, permitidos).
CAMINOS_005: dict[str, tuple[dict, set[str], set[tuple[str, str]]]] = {
    "PENDIENTE_AUTORIZACION_COLOGE": (
        MATERIAL_GUERRA,
        {"oficial.bim11", "cmdte.bim11", "jlog.1de", "jlog.cologe", "auditor"},
        {("FIRMAR", "jlog.cologe"), ("RECHAZAR", "jlog.cologe")},
    ),
    "APROBADA_AUTOMATICA": (
        cuerpo(("INT-001", 1)),
        {"oficial.bim11", "cmdte.bim11", "jlog.1de", "jalm.sinte", "almacenero.sinte", "auditor"},
        {("DESPACHAR", "almacenero.sinte")},
    ),
}


@pytest.fixture
def preparar_005(cliente, login, monkeypatch):
    """Solicitud con la conformidad dada, en el camino que deciden las reglas."""
    monkeypatch.setattr(obtener_configuracion(), "umbral_aprobacion_automatica", Decimal("500"))

    def _preparar(camino: str) -> str:
        rid = crear_enviada(cliente, login, CAMINOS_005[camino][0])
        firmar_hasta(cliente, login, rid, ("cmdte.bim11", "jlog.1de"))
        return rid

    return _preparar


@pytest.mark.parametrize("usuario", USUARIOS)
@pytest.mark.parametrize("accion", list(ACCIONES))
@pytest.mark.parametrize("camino", list(CAMINOS_005))
def test_caminos_005_solo_actua_quien_corresponde(
    cliente, login, motor, preparar_005, camino, accion, usuario
):
    _, la_ven, permitidos = CAMINOS_005[camino]
    rid = preparar_005(camino)
    antes = estado_actual(motor, rid)
    assert antes[0] == camino.removesuffix("_AUTOMATICA")
    permitida = (accion, usuario) in permitidos
    if permitida and accion == "DESPACHAR":
        respuesta = despachar(cliente, login, rid, {"INT-001": 1}, usuario)
    else:
        respuesta = ACCIONES[accion](cliente, rid, login(usuario))

    if permitida:
        esperado = 201
    elif usuario.split(".")[0] not in ROLES_ENDPOINT[accion]:
        esperado = 403
    else:
        esperado = 409 if usuario in la_ven else 404
    cambio = estado_actual(motor, rid) != antes
    registrar(
        "accion_permitida" if permitida else "accion_denegada",
        f"{camino}/{accion}/{usuario}",
        esperado,
        respuesta.status_code,
        respuesta.status_code == esperado and cambio == permitida,
    )


@pytest.mark.parametrize("usuario", USUARIOS)
@pytest.mark.parametrize("camino", list(CAMINOS_005))
def test_caminos_005_consulta_solo_quien_corresponde(cliente, login, preparar_005, camino, usuario):
    rid = preparar_005(camino)
    la_ve = usuario in CAMINOS_005[camino][1]
    esperado = 200 if la_ve else 404
    for recurso in ("", "/firmas", "/verificacion", "/historial", "/documento"):
        respuesta = cliente.get(f"{URL}/{rid}{recurso}", headers=login(usuario))
        registrar(
            "consulta_propia" if la_ve else "consulta_ajena",
            f"{camino}/GET{recurso}/{usuario}",
            esperado,
            respuesta.status_code,
            respuesta.status_code == esperado,
        )


def test_el_cologe_no_ve_el_material_de_guerra_antes_de_su_nivel(cliente, login):
    rid = crear_enviada(cliente, login, MATERIAL_GUERRA)
    firmar_hasta(cliente, login, rid, ("cmdte.bim11",))
    respuesta = cliente.get(f"{URL}/{rid}", headers=login("jlog.cologe"))
    registrar(
        "consulta_ajena",
        "PENDIENTE_CONFORMIDAD/GET/jlog.cologe (material de guerra)",
        404,
        respuesta.status_code,
        respuesta.status_code == 404,
    )


# --- Usuarios sin unidad o sin jurisdicción (caso límite de spec.md) ---

SIN_JURISDICCION = [
    # Un comandante cuyo órgano es una División, no una UNIDAD.
    ("cmdte.sin.unidad", "COMANDANTE_UNIDAD", "1DE"),
    # Un oficial de logística asignado a una División: no tiene unidad.
    ("oficial.sin.unidad", "OFICIAL_LOGISTICA", "1DE"),
    # Un jefe de logística asignado a una unidad: no tiene Gran Unidad a su cargo.
    ("jlog.sin.gu", "JEFE_LOGISTICA_GU", "BIM-11"),
]


@pytest.fixture
def usuarios_sin_jurisdiccion(motor):
    with motor.begin() as conexion:
        for usuario, rol, organo in SIN_JURISDICCION:
            conexion.execute(
                text(
                    "INSERT INTO usuario (id, usuario, nombre_completo, hash_contrasena, rol, "
                    "organo_id) SELECT :id, :u, :n, hash_contrasena, CAST(:r AS rol), :o "
                    "FROM usuario "
                    "WHERE usuario = 'oficial.bim11' ON CONFLICT (usuario) DO NOTHING"
                ),
                {
                    "id": uuid.uuid4(),
                    "u": usuario,
                    "n": f"Prueba {usuario}",
                    "r": rol,
                    "o": id_fijo("organo", organo),
                },
            )
    nombres = [u for u, _, _ in SIN_JURISDICCION]
    yield nombres
    # No deben quedar en la base de pruebas: otras pruebas cuentan los usuarios de los seeds.
    with motor.begin() as conexion:
        conexion.execute(text("DELETE FROM usuario WHERE usuario = ANY(:u)"), {"u": nombres})


@pytest.mark.parametrize("estado", ["PENDIENTE_VB_UNIDAD", "PENDIENTE_CONFORMIDAD"])
def test_usuario_sin_jurisdiccion_no_ve_ni_actua(cliente, login, usuarios_sin_jurisdiccion, estado):
    rid = preparar(cliente, login, estado)
    for usuario in usuarios_sin_jurisdiccion:
        cabeceras = login(usuario)
        bandeja = cliente.get(URL, headers=cabeceras).json()
        registrar(
            "sin_jurisdiccion",
            f"{estado}/bandeja/{usuario}",
            0,
            bandeja["total"],
            bandeja["total"] == 0,
        )
        detalle = cliente.get(f"{URL}/{rid}", headers=cabeceras)
        registrar(
            "sin_jurisdiccion",
            f"{estado}/GET/{usuario}",
            404,
            detalle.status_code,
            detalle.status_code == 404,
        )
    for usuario in ("cmdte.sin.unidad", "jlog.sin.gu"):
        respuesta = ACCIONES["FIRMAR"](cliente, rid, login(usuario))
        registrar(
            "sin_jurisdiccion",
            f"{estado}/FIRMAR/{usuario}",
            404,
            respuesta.status_code,
            respuesta.status_code == 404,
        )
    respuesta = cliente.post(URL, json=INTENDENCIA, headers=login("oficial.sin.unidad"))
    registrar(
        "sin_jurisdiccion",
        "registrar/oficial.sin.unidad",
        403,
        respuesta.status_code,
        respuesta.status_code == 403,
    )


# --- Incremento 006: reportes y gestión de ítems (contracts/api.md, matriz EQ-01) ---

FIRMANTES_006 = ["oficial.bim11", "cmdte.bim11", "jlog.1de", "jlog.cologe", "jalm.sinte"]
USUARIOS_006 = [None, "almacenero.sinte", *FIRMANTES_006, "auditor", "admin"]
ITEM_006 = id_fijo("item", "INT-001")
ITEM_NUEVO_006 = {
    "codigo": "EQ-001",
    "nombre": "Ítem de prueba EQ-01",
    "categoria": "INTENDENCIA",
    "unidad_medida": "unidad",
    "valor_unitario": "10.00",
}

# endpoint → (llamada, código de éxito, usuarios que lo logran)
ENDPOINTS_006: dict[str, tuple[Callable, int, set[str]]] = {
    "GET /reportes/panel-almacen": (
        lambda c, h: c.get("/api/v1/reportes/panel-almacen", headers=h),
        200,
        {"almacenero.sinte"},
    ),
    "GET /reportes/resumen": (
        lambda c, h: c.get("/api/v1/reportes/resumen", headers=h),
        200,
        set(FIRMANTES_006),
    ),
    "POST /catalogo/items": (
        lambda c, h: c.post("/api/v1/catalogo/items", json=ITEM_NUEVO_006, headers=h),
        201,
        {"admin"},
    ),
    "PATCH /catalogo/items/{id}": (
        lambda c, h: c.patch(
            f"/api/v1/catalogo/items/{ITEM_006}", json={"nombre": "Ración EQ-01"}, headers=h
        ),
        200,
        {"admin"},
    ),
    "POST /catalogo/items/{id}/desactivar": (
        lambda c, h: c.post(f"/api/v1/catalogo/items/{ITEM_006}/desactivar", headers=h),
        200,
        {"admin"},
    ),
}


@pytest.mark.parametrize("usuario", USUARIOS_006)
@pytest.mark.parametrize("endpoint", list(ENDPOINTS_006))
def test_006_reportes_e_items_solo_para_su_rol(cliente, login, endpoint, usuario):
    llamada, exito, permitidos = ENDPOINTS_006[endpoint]
    esperado = 401 if usuario is None else exito if usuario in permitidos else 403
    respuesta = llamada(cliente, login(usuario) if usuario else {})
    registrar(
        "006",
        f"{endpoint}/{usuario or 'sin_sesion'}",
        esperado,
        respuesta.status_code,
        respuesta.status_code == esperado,
    )


# --- Incremento 007: el aviso de pedido inusual (aclaración Q2; research R8) ---

# Quién ve el detalle de una solicitud enviada de BIM-11 y si debe ver el aviso.
VISIBILIDAD_AVISO_007 = {
    "oficial.bim11": False,  # quien pide nunca ve que su pedido fue marcado
    "cmdte.bim11": True,
    "jlog.1de": True,
    "auditor": True,
}


@pytest.mark.parametrize("usuario", list(VISIBILIDAD_AVISO_007))
def test_007_el_aviso_inusual_solo_lo_ven_quienes_revisan(cliente, login, modelo_detector, usuario):
    rid = crear_enviada(cliente, login, cuerpo(("INT-001", 400)))
    respuesta = cliente.get(f"{URL}/{rid}", headers=login(usuario))
    assert respuesta.status_code == 200, respuesta.text
    visible = respuesta.json()["aviso_inusual"] is not None
    esperado = VISIBILIDAD_AVISO_007[usuario]
    registrar(
        "007_aviso", f"aviso_inusual/{usuario}", int(esperado), int(visible), visible == esperado
    )
