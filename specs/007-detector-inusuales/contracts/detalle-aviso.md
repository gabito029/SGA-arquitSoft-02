# Contrato: campo `aviso_inusual` del detalle de una solicitud

`GET /api/v1/requerimientos/{id}` y las respuestas que devuelven el detalle (registrar, editar,
enviar, firmar, etc.) agregan un campo opcional. No hay endpoints nuevos.

```json
"aviso_inusual": {
  "mensaje": "Esta solicitud pide cantidades inusuales en 1 ítem. Revísela con cuidado antes de firmar.",
  "modelo_version": "2026-12-15T21:00:00Z-n450",
  "evaluado_en": "2026-12-15T21:05:12Z",
  "items": [
    {
      "item_id": "…",
      "codigo": "INT-001",
      "nombre": "Ración de campaña",
      "variable": "CANTIDAD",
      "pedido": "400",
      "promedio": "40.00",
      "factor": "10.00",
      "referencia": "UNIDAD",
      "motivo": "Pide 10 veces más que el promedio de su unidad para este ítem (promedio: 40; pedido: 400)."
    }
  ]
}
```

## Reglas

| Caso | Valor de `aviso_inusual` |
|---|---|
| El actor es `OFICIAL_LOGISTICA` | `null`, siempre (aclaración Q2; EQ-01) |
| La solicitud no se evaluó (borrador, enviada antes de 007, sin modelo o con falla) | `null` |
| Se evaluó y no se marcó ningún ítem | `null` |
| Se evaluó y se marcó al menos un ítem | Un objeto con `items` no vacío |

- Los números van como texto decimal, igual que `monto_total`.
- Con `variable = "MONTO"`, `pedido` y `promedio` están en soles y el motivo dice "S/".
- Con `referencia = "GENERAL"`, el motivo dice "frente al promedio de todas las unidades".
- El campo **no cambia** ningún otro dato de la respuesta, en particular `acciones_disponibles`
  (FR-005).

## Plantillas del motivo

- Unidad: `Pide {f} veces más que el promedio de su unidad para este ítem (promedio: {p}; pedido: {q}).`
- General: `Pide {f} veces más que el promedio de todas las unidades para este ítem (promedio: {p}; pedido: {q}).`
- Monto: `El monto es {f} veces el promedio de su unidad para este ítem (promedio: S/ {p}; pedido: S/ {q}).`

`{f}` se redondea a un entero si es ≥ 10 y a un decimal si es menor (por ejemplo, "3,5 veces"). Se
usa coma decimal (es-PE).
