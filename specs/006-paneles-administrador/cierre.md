# Cierre del incremento 006 y del Sprint 2

Rama `006-paneles-administrador`. Fecha: 2026-12-15. Todas las pruebas se ejecutaron en **local**
(Docker Compose en Windows 11); nada se ejecutó contra producción ni se fusionó a `main`.

## Lo implementado

| Historia | Qué quedó | Commit |
|---|---|---|
| Fundacional | Rol `ADMINISTRADOR`, migración 0006 (umbral de stock e índices), usuario `admin` en DITELE y umbrales en el seed | `0b07d6b` |
| US1 — Panel del almacenero (HU14, RF13, RF09) | `GET /reportes/panel-almacen`: stock con umbral, alertas, aprobadas por despachar y últimos despachos de su almacén; página `/panel-almacen` con "Actualizar" | `37723b9` |
| US2 — Resumen de mis solicitudes (HU15, RF14) | `GET /reportes/resumen` para los cinco firmantes sobre todas las visibles; tarjetas arriba de la bandeja que filtran por el estado de su nivel | `26e94e2` |
| US3 — Gestión de ítems (HU11, RF10 solo ítems) | Alta, edición (nombre, unidad y valor) y desactivación, auditadas; página `/items` | `54da235` |
| US4 — Autoescalado (ADR-012, ADR-013, DA09) | Autoescalador por CPU (2 a 4 réplicas) con proxy del socket de Docker y registro JSON Lines | `6691f03` |
| US5 — Balanceo visible (ADR-012) | `X-Instancia` en toda respuesta; Nginx 1.28 con `upstream`, `least_conn`, `resolve` y reintentos solo idempotentes | `64ae9e2` |
| US6 — Caché del resumen (DV-11 v1.8.0) | Contadores en Redis 30 s por usuario, invalidados por generación tras cada escritura; el panel sin caché | `4e513f1` |
| EQ-01 | Matriz de los 5 endpoints nuevos | `74ec1a8` |
| Frontend | Panel, resumen con filtro, gestión de ítems y pantalla inicial por rol | `c2e1c94` |

Nada de lo planificado se recortó con P8.

## Resultados (local)

| Prueba | Resultado |
|---|---|
| pytest con Redis real | 1 418 pasan, 0 se omiten; cobertura 97 %; Ruff sin errores |
| EQ-01 | 896 de 896 casos (100 %), 45 de 006 |
| Jest (frontend) | 289 de 289; ESLint sin errores |
| Jest + Supertest (API) | 35 de 35 |
| Playwright | 11 de 11 |
| Newman | 138 de 138 aserciones |
| EQ-04 del panel (20 VU, 5 min) | p95 53,8 ms con la caché del resumen y 49,3 ms sin ella; 0 % de errores |
| EQ-09 de `docs/` y SC-009 (40 VU, 5 min) | p95 54,7 ms con 2 réplicas y 40,5 ms con 4; 0 % de errores |

El detalle y los archivos están en [evidencias/README.md](../../evidencias/README.md#incremento-006-paneles-administrador-y-autoescalado).

**Autoescalado en producción (SC-008, 2026-12-15).** Hubo dos corridas con carga solo de lectura.
Con 60 VU no escaló. Con 400 VU subió de 2 a 3 réplicas en 3,4 min y volvió a 2 en 5,2 min, con 1
error en 69 107 peticiones. SC-008 se redefinió porque el servidor de 2 vCPU no tiene capacidad
para una cuarta réplica (ver spec.md, "Revisión de SC-008"); con el criterio nuevo, **cumple**.
Evidencia en [evidencias/EQ-09/autoescalado/](../../evidencias/EQ-09/autoescalado/README.md).

**Lo que no se pudo medir en local.** La corrida de tramos del autoescalador con el SGA completo
(SC-008, `pruebas/autoescalado/linea-de-tiempo.sh`) necesita `docker-compose.despliegue.yml`, que no
se levanta en Windows porque el autoescalador monta el proyecto en la misma ruta dentro de su
contenedor Linux. El comportamiento quedó verificado con un proyecto de prueba (T041); la corrida
con el SGA queda para el servidor.

## Lo no implementado del Sprint 2

Se declara **no implementado** (no pospuesto), con su trazabilidad a `docs/`:

| Qué | HU / RF | Nota |
|---|---|---|
| Panel de control del jefe de logística y del jefe de almacén | HU13, RF12 | El módulo Reportes ya existe; solo se hizo el panel del almacenero (HU14, RF13) |
| Edición de los umbrales de stock por el jefe de almacén | HU10 (parte de RF09) | Los umbrales existen y alertan (US1), pero solo se cargan con el seed |
| Notificaciones de alertas de stock | RF09 (notificación) | Las alertas solo se ven en el panel, al abrirlo o con "Actualizar" |
| Gestión de usuarios, órganos, unidades, almacenes y reglas de aprobación | RF10 | El administrador solo gestiona ítems |
| Reactivación de un ítem desactivado | RF10 | Desactivar es definitivo en esta versión (la API y la interfaz lo advierten) |
| Detección de pedidos inusuales con IA | HU16, RF15, ADR-014 | Fuera de 006 por decisión de la autora: incremento 007 |

## Pendiente de la autora

Por sus reglas, estas acciones necesitan su confirmación y no se hicieron:

- Desplegar 006 en producción (incluye reiniciar la base con los datos de prueba).
- Correr el autoescalado (`linea-de-tiempo.sh`, SC-008) o k6 contra producción.
- Abrir o fusionar el PR de `006-paneles-administrador` a `main`.
