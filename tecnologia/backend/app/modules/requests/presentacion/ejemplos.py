"""Ejemplos de la documentación OpenAPI de requerimientos.

Los ítems, los órganos y el almacén son los de los datos de prueba (``seeds/cargar.py``), así que
los cuerpos de entrada se pueden enviar tal cual desde Swagger UI. Los identificadores de
solicitudes y firmas son ilustrativos.
"""

from typing import Any

_RACION_ID = "003f8e6b-80a4-5cce-9b36-a9f76dc4d3fe"
_UNIFORME_ID = "ce803a68-63f1-5795-a218-145801c0c119"
_SOLICITUD_ID = "7b0c9c1e-52a5-4c0e-9d0b-1f6f5a3c2d10"
_FIRMA_VB_ID = "0d5f4a52-8f0e-4f43-8a39-6a1f0f6f7c01"
_FIRMA_ACTA_ID = "0d5f4a52-8f0e-4f43-8a39-6a1f0f6f7c04"
_HUELLA = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
_METODO = "ed25519-sha256-v1"

_UNIDAD = {
    "id": "e886cf9d-eb68-5d4b-b503-dcf0ce5fca42",
    "codigo": "BIM-11",
    "nombre": "Batallón de Infantería Motorizado N.° 11",
}
_GRAN_UNIDAD = {
    "id": "07d8150c-170f-5cc5-a724-e4290770b129",
    "codigo": "1DE",
    "nombre": "1.ª División de Ejército",
}
_ALMACEN = {
    "id": "3a882614-76ab-5441-9777-e672f40dde71",
    "codigo": "SINTE",
    "nombre": "Almacén de Intendencia",
}
_RACION = {
    "id": _RACION_ID,
    "codigo": "INT-001",
    "nombre": "Ración de campaña",
    "categoria": "INTENDENCIA",
    "unidad_medida": "unidad",
    "valor_unitario": "35.50",
}
_UNIFORME = {
    "id": _UNIFORME_ID,
    "codigo": "INT-002",
    "nombre": "Uniforme de campaña",
    "categoria": "INTENDENCIA",
    "unidad_medida": "unidad",
    "valor_unitario": "180.00",
}
_OBSERVACION = "Llegaron 9 de 10 raciones"


def _items(despachado: bool = False, recibido: bool = False) -> list[dict[str, Any]]:
    return [
        {
            "item": _RACION,
            "cantidad_solicitada": 10,
            "cantidad_despachada": 10 if despachado else None,
            "cantidad_recibida": 9 if recibido else None,
            "observacion": _OBSERVACION if recibido else None,
        },
        {
            "item": _UNIFORME,
            "cantidad_solicitada": 5,
            "cantidad_despachada": 5 if despachado else None,
            "cantidad_recibida": 5 if recibido else None,
            "observacion": None,
        },
    ]


def _solicitud(
    estado: str, acciones: list[str], monto: str | None = "1255.00", despachado: bool = False
) -> dict[str, Any]:
    return {
        "id": _SOLICITUD_ID,
        "codigo": "REQ-2026-000001",
        "estado": estado,
        "categoria": "INTENDENCIA",
        "unidad": _UNIDAD,
        "gran_unidad": _GRAN_UNIDAD,
        "almacen": _ALMACEN,
        "monto_total": monto,
        "items": _items(despachado),
        "creado_en": "2026-12-03T14:00:00Z",
        "actualizado_en": "2026-12-03T14:05:00Z",
        "acciones_disponibles": acciones,
    }


# --- Registrar ---

REGISTRAR_ENTRADA = {
    "10 raciones y 5 uniformes": {
        "items": [
            {"item_id": _RACION_ID, "cantidad": 10},
            {"item_id": _UNIFORME_ID, "cantidad": 5},
        ]
    }
}
REGISTRAR_SALIDA = _solicitud("BORRADOR", ["EDITAR", "ENVIAR", "ANULAR"], monto=None)

# --- Firmar ---

FIRMAR_ENTRADA = {
    "Firmar (aprobar)": {"decision": "APROBAR", "documento_revisado": True},
    "Rechazar con motivo": {
        "decision": "RECHAZAR",
        "motivo": "La cantidad supera la dotación de la unidad",
        "documento_revisado": True,
    },
}
# Respuesta al visto bueno del comandante: lo siguiente le toca a la División/Brigada.
FIRMAR_SALIDA = _solicitud("PENDIENTE_CONFORMIDAD", [])

# --- Despachar ---

DESPACHAR_ENTRADA = {
    "Despachar todo lo solicitado": {
        "items": [
            {"item_id": _RACION_ID, "cantidad": 10},
            {"item_id": _UNIFORME_ID, "cantidad": 5},
        ]
    }
}
DESPACHAR_SALIDA = _solicitud("EN_TRANSITO", [], despachado=True)

# --- Acta de recepción ---

ACTA_ENTRADA = {
    "Recepción con una diferencia": {
        "items": [
            {"item_id": _RACION_ID, "cantidad_recibida": 9, "observacion": _OBSERVACION},
            {"item_id": _UNIFORME_ID, "cantidad_recibida": 5},
        ]
    }
}
ACTA_SALIDA = {
    "id": "5d8a7e36-3a52-4b43-9a7c-0c8c1f6d2e11",
    "requerimiento_id": _SOLICITUD_ID,
    "firma": {
        "id": _FIRMA_ACTA_ID,
        "nivel": "ACTA_RECEPCION",
        "decision": "APROBAR",
        "firmante": "Oficial de logística BIM-11",
        "rol": "OFICIAL_LOGISTICA",
        "organo": _UNIDAD,
        "huella_sha256": _HUELLA,
        "metodo": _METODO,
        "firmado_en": "2026-12-03T20:00:00Z",
    },
    "tiene_diferencias": True,
    "items": _items(despachado=True, recibido=True),
}

# --- Verificación ---

VERIFICACION_SALIDA = {
    "requerimiento_id": _SOLICITUD_ID,
    "resultado": "INTEGRA",
    "firmas": [
        {
            "firma_id": _FIRMA_VB_ID,
            "nivel": "VB_UNIDAD",
            "resultado": "INTEGRA",
            "firmante": "Comandante BIM-11",
            "firmado_en": "2026-12-03T14:05:00Z",
        }
    ],
}
VERIFICACION_PDF_SALIDA = {
    "resultado": "ALTERADO",
    "motivo": "El archivo no coincide con el documento emitido: fue modificado después de su "
    "emisión.",
    "documento": {
        "codigo_verificacion": "SGA-7K2M-9QXP-4RTA",
        "tipo": "REQUERIMIENTO",
        "requerimiento_id": _SOLICITUD_ID,
        "requerimiento_codigo": "REQ-2026-000001",
        "emitido_en": "2026-12-03T14:10:00Z",
        "sellos": [
            {
                "firma_id": _FIRMA_VB_ID,
                "nivel": "VB_UNIDAD",
                "decision": "APROBAR",
                "firmante": "Comandante BIM-11",
                "rol": "COMANDANTE_UNIDAD",
                "organo": {"codigo": _UNIDAD["codigo"], "nombre": _UNIDAD["nombre"]},
                "firmado_en": "2026-12-03T14:05:00Z",
                "metodo": _METODO,
                "huella_sha256": _HUELLA,
                "motivo": None,
            }
        ],
    },
}
