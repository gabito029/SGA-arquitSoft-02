# Contrato de la API: cambios de 005

- `POST /api/v1/requerimientos/{id}/enviar`: ya no responde 409 REQUIERE_COLOGE.
- `POST /api/v1/requerimientos/{id}/firmas`: también lo usa `JEFE_LOGISTICA_COLOGE` (nivel
  `AUTORIZACION_COLOGE`). Mismo cuerpo: `decision`, `documento_revisado`, `motivo`. Mismos errores:
  401, 403, 404 (no llegó a su nivel), 409 y 422.
- `GET …/historial`: `accion` admite `APROBACION_AUTOMATICA`, con `motivo`.
- `GET …/firmas` y `…/documento`: `nivel` admite `AUTORIZACION_COLOGE`.
- Los demás endpoints no cambian.
