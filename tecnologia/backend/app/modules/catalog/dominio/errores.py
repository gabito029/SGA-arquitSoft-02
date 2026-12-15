"""Errores del catálogo (incremento 006, gestión de ítems del administrador)."""

from app.core.errores import Conflicto, NoEncontrado, Validacion


class CodigoDuplicado(Conflicto):
    codigo_por_defecto = "CODIGO_DUPLICADO"
    mensaje_por_defecto = "Ya existe un ítem con ese código."


class ItemInactivo(Conflicto):
    codigo_por_defecto = "ITEM_INACTIVO"
    mensaje_por_defecto = "El ítem ya está desactivado."


class CampoNoEditable(Validacion):
    codigo_por_defecto = "CAMPO_NO_EDITABLE"
    mensaje_por_defecto = "El código y la categoría de un ítem no se pueden cambiar."


class ItemNoEncontrado(NoEncontrado):
    mensaje_por_defecto = "El ítem no existe."
