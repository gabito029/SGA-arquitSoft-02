# Cierre del incremento 007: detector de pedidos inusuales (HU16, RF15, ADR-014)

Rama `007-detector-inusuales`. Fecha: 2026-12-16. Todas las pruebas se ejecutaron en **local**
(Docker Compose en Windows 11). **No** se fusionó a `main` ni se desplegó: eso espera la
confirmación de la autora.

## Lo implementado

| Parte | Qué quedó | Commit |
|---|---|---|
| Base | scikit-learn, configuración, volumen `modelos_ia`, migración 0007 (historial y aviso), dominio y puertos del módulo Reglas | `0877aed` |
| US1: aviso en el detalle | Historial ficticio en los seeds (448 líneas, semilla 2026), Isolation Forest entrenado en el servidor, aviso con el motivo frente al promedio de la unidad para el ítem, oculto al `OFICIAL_LOGISTICA` | `d6b64f2` |
| US2: a prueba de fallas | Sin modelo, con modelo dañado o si el detector falla, la solicitud se envía y se firma igual, sin aviso y con una advertencia en el log | `9621d8d` |
| US3: reentrenar y medir | `python -m app.modules.rules.entrenar` (suma solo aprobadas y despachadas, sin duplicar) y `python -m app.modules.rules.evaluar` | `3d9394d`, `86e6305` |
| Frontend | `AvisoInusual` (informativo, `role="status"`, contraste AA) y nota por ítem en el detalle | `3b2e775` |
| Pruebas externas | EQ-01 ampliada, Supertest y Postman del aviso | `15d5571` |

Decisión durante la implementación: la tabla `aviso_inusual` guarda también el pedido (`numeric`)
para no perder decimales en los motivos por monto (data-model.md actualizado).

## Resultados (local)

| Criterio | Resultado | Evidencia |
|---|---|---|
| SC-001 avisa a los inusuales y no a los habituales | Cumple: 40 de 40 inusuales con aviso, 0 de 200 habituales | `evidencias/IA/informe.md` |
| SC-002 igual con detector, sin modelo y fallando | Cumple (pruebas de US2) | `tests/integracion/` |
| SC-003 precisión ≥ 0,80 | **Cumple**: precisión 1,00, exhaustividad 1,00 (240 casos, semilla 4242) | `evidencias/IA/metricas.json` |
| SC-004 detalle y envío p95 < 2 s con 20 VU | **Pendiente**: el script está listo (`tecnologia/pruebas/k6/eq04_007_detalle.js`), pero no se ejecutó porque necesita la contraseña de demostración y auto mode bloqueó leerla del `.env` | — |
| SC-005 sin salida a la red | Cumple: ningún cliente HTTP (`httpx`, `requests`, `urllib`, `aiohttp`, `socket`) en `app/modules/rules/`; la única dependencia nueva es scikit-learn, que no hace llamadas de red | revisión de código |
| SC-006 reentrena en < 1 min y persiste | Cumple: 462 líneas en 2,3 s; `detector.joblib` siguió en el volumen tras recrear el contenedor; `--si-no-existe` no reentrena si ya hay modelo | quickstart §5 |
| SC-007 motivos claros con promedio y pedido | Cumple: "Pide 12 veces más que el promedio de su unidad para este ítem (promedio: 11; pedido: 135)." | `evidencias/IA/informe.md` |

| Prueba | Resultado |
|---|---|
| pytest con cobertura | 1 527 pasan, 5 omitidas (necesitan Redis real; en CI corren); cobertura 98 %; Ruff sin errores |
| Jest (frontend) | 294 de 294; cobertura de líneas 100 %; ESLint y tsc sin errores |
| Jest + Supertest (API) | 38 de 38 |
| Quickstart | §1, §4 (sin modelo: el servidor sigue respondiendo y el comando lo regenera), §5 y §6 recorridos; §2 y §3 están cubiertos por Supertest y pytest |

## Lo no implementado o pendiente

- **SC-004 (k6 local)**: falta ejecutarlo. Con la contraseña de demostración definida:
  `cd tecnologia/pruebas && k6 run -e CONTRASENA=... --summary-export ../../evidencias/EQ-04/007-detalle/k6-resumen.json k6/eq04_007_detalle.js`

## Lo que espera a la autora

- Ejecutar SC-004 (arriba).
- Fusionar `007-detector-inusuales` a `main` y desplegar. La migración 0007 y el volumen
  `modelos_ia` se aplican con el despliegue; el entrypoint entrena el modelo al arrancar si no existe.

## Límites

Los datos son ficticios y el conjunto de prueba sale del mismo generador que el historial: la
métrica muestra que el detector hace lo que se diseñó, no cómo se comportará con pedidos reales.
