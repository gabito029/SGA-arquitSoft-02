# SGA: Sistema de Gestión de Almacén con Firma Digital

[![CI](https://github.com/gabito029/SGA-arquitSoft-02/actions/workflows/ci.yml/badge.svg)](https://github.com/gabito029/SGA-arquitSoft-02/actions/workflows/ci.yml)
[![CD](https://github.com/gabito029/SGA-arquitSoft-02/actions/workflows/cd.yml/badge.svg)](https://github.com/gabito029/SGA-arquitSoft-02/actions/workflows/cd.yml)

**En producción:** **https://sga.bluescreen404.me** (usuarios de demostración con datos ficticios).

**Autora:** Rodrigo Cutipa, Gabriela Ana ·
**Curso:** IS488 Arquitectura de Software, Universidad Nacional de San Cristóbal de Huamanga
(UNSCH) 
. **Docente Teoria:** Ing. Richard Zapata Casaverde
· **Docente Laboratorio:** Ing. Lizbeth Jaico Quispe

## Descripción

Aplicación web académica para gestionar los requerimientos de materiales que las unidades del
**Ejército del Perú** hacen a sus almacenes. Reemplaza los oficios en papel y las firmas físicas
por requerimientos digitales que recorren el **conducto regular** (unidad, División o Brigada y
almacén), con una **firma digital Ed25519** en cada nivel, despacho con control de stock, **acta de
recepción firmada**, línea de tiempo auditada y **PDF verificable** de cada documento firmado.

- **Problema:** cada requerimiento exige oficios con firmas físicas en cada nivel, no hay
  visibilidad del estado de un pedido y no existe un sistema único para controlar el inventario.
- **Caso de estudio:** Comando Logístico del Ejército (COLOGE), Servicio de Intendencia y unidades
  de las Divisiones de Ejército. Todos los datos del sistema son ficticios.

## Arquitectura

La arquitectura se diseñó en el Sprint 1 y está en [`docs/`](docs/), que es la fuente de verdad del
proyecto.

| Tema | Decisión | Documento |
|---|---|---|
| Estilo | Monolito modular con ocho módulos (ADR-001); siete implementados en el Sprint 2 (Reportes queda para un incremento posterior) | [Estilo arquitectónico](docs/02-arquitectura-software/estilo-arquitectonico.md) |
| Enfoque | Clean Architecture dentro de cada módulo: dominio, aplicación, infraestructura y presentación (ADR-002) | [Enfoque arquitectónico](docs/02-arquitectura-software/enfoque-arquitectonico.md) |
| Componentes | Identidad, Catálogo, Requerimientos, Reglas, Firma digital, Inventario y Auditoría (en `tecnologia/backend/app/modules/`); Reportes, pendiente | [Componentes](docs/02-arquitectura-software/componentes-arquitectonicos.md) |
| Decisiones | ADR-001 a ADR-013 | [Decisiones arquitectónicas](docs/01-analisis-de-sistema/07-decisiones-arquitectonicas.md) |
| Diseño interno | Capas, clases, estados del requerimiento, SOLID | [Diseño interno](docs/03-diseno-de-software/diseno-interno/diseno-interno-de-modulos.md) · [Principios](docs/03-diseno-de-software/diseno-interno/principios-de-diseno.md) |
| Modelo C4 | Contexto, contenedores, componentes y código | [N1](docs/04-modelo-c4/Nivel1-DiagramadeContextodelSistema.md) · [N2](docs/04-modelo-c4/Nivel2-DiagramadeContenedores.md) · [N3](docs/04-modelo-c4/Nivel3-DiagramadeComponentes.md) · [N4](docs/04-modelo-c4/Nivel4-DiagramadeCodigo.md) |
| Requisitos | 13 historias, 12 requisitos funcionales, 9 atributos de calidad y sus escenarios | [Análisis del sistema](docs/01-analisis-de-sistema/) |

Cómo se llevó esta arquitectura a código: [SOLID y patrones](docs-sprint2/SOLID-y-patrones.md) ·
[Análisis de la base de datos y de la caché](docs-sprint2/BD-y-cache.md) ·
[Sprint 2: actividades y entregables](docs-sprint2/SPRINT-2.md).

## Stack

| Capa | Tecnología |
|---|---|
| Frontend | React 18 + TypeScript (Vite), lucide-react |
| Backend | Python + FastAPI, SQLAlchemy, Pydantic, Alembic |
| Firma digital y PDF | `cryptography` (SHA-256 + Ed25519) y ReportLab |
| Base de datos | PostgreSQL 16 |
| Proxy, balanceo y HTTPS | Nginx (TLS 1.2/1.3, cabeceras de caché para CDN) |
| Caché compartida | Redis 7, opcional y solo para el catálogo (desviación aprobada DV-11) |
| Contenedores | Docker Compose |
| Pruebas y calidad | pytest + httpx (backend), Jest + Testing Library (frontend), Jest + Supertest (reglas de negocio por la API), Playwright (E2E en el navegador), Postman/Newman, k6, Lighthouse, Ruff, ESLint |
| CI/CD | GitHub Actions: CI en cada push y CD por SSH al servidor de producción |
| Producción | AWS EC2 (us-east-2) con Docker Compose, detrás de Cloudflare (DNS, CDN y HTTPS "Full (strict)"); monitoreo con Uptime Kuma |

## Cómo levantarlo

Requisitos: Docker Desktop con Docker Compose v2. Para correr las pruebas fuera de Docker: Python
3.12 o superior y Node.js 20.

```bash
cd tecnologia
cp .env.example .env                                      # completar los valores; nunca se versiona
python backend/scripts/generar_clave_firma.py >> .env     # clave Ed25519 del sistema (requiere el entorno virtual del backend)
docker compose up --build -d                              # db, cache (Redis), api y web
curl -s http://localhost:8080/health                      # HTTP, solo en el entorno local
curl -ks https://localhost:8443/health                    # HTTPS (certificado autofirmado)
```

Para empezar con la base vacía (solo los seeds): `docker compose down -v && docker compose up -d`.

Guías paso a paso: [quickstart de 001](specs/001-flujo-solicitud/quickstart.md) (flujo
completo), [quickstart de 002](specs/002-documento-firmado/quickstart.md) (documento y PDF) y
[quickstart de 003](specs/003-calidad-final/quickstart.md) (E2E, Redis, HTTPS y despliegue).

Para escalar la API: `docker compose up -d --scale api=2 api`. Todas las instancias comparten el
catálogo en Redis. Con `CACHE_BACKEND=memoria` cada instancia usa su propia caché, y con
`CATALOGO_CACHE_ACTIVA=false` no hay caché. Si Redis cae, la API lee de PostgreSQL.

### URLs

| Servicio | URL |
|---|---|
| Aplicación web | http://localhost:8080 · https://localhost:8443 |
| Swagger UI (OpenAPI) | http://localhost:8080/docs |
| Esquema OpenAPI | http://localhost:8080/openapi.json |
| Salud | http://localhost:8080/health |
| Verificar un PDF (web) | http://localhost:8080/verificar |

### Usuarios de prueba

Todos usan la contraseña que se define en `CONTRASENA_DEMO` del `.env`; esa contraseña no se
versiona.

| Usuario | Rol | Órgano |
|---|---|---|
| `oficial.bim11` | Oficial de logística | Unidad BIM-11 (1DE) |
| `cmdte.bim11` | Comandante de la unidad | Unidad BIM-11 (1DE) |
| `jlog.1de` | Jefe de logística de la Gran Unidad | 1.ª División de Ejército |
| `jalm.sinte` | Jefe de almacén | Almacén de Intendencia |
| `almacenero.sinte` | Almacenero | Almacén de Intendencia |
| `oficial.bim21` · `jlog.2de` | Para probar el aislamiento entre unidades | Unidad y División distintas |
| `auditor` | Auditor (solo consulta y verificación) | Inspectoría General |

## Producción

El sistema está desplegado en **https://sga.bluescreen404.me** (incremento 004).

```text
Navegador ──HTTPS──▶ Cloudflare (DNS, CDN de lo estático, TLS ≥ 1.2)
                        │ HTTPS "Full (strict)" con certificado de origen
                        ▼
      EC2 c7i-flex.large · Ubuntu 24.04 · Docker Compose (us-east-2)
      Nginx :443 ──▶ api ×2 (FastAPI) ──▶ PostgreSQL 16 · Redis 7
         :80 → 301 a HTTPS      │
                                └─ PDF firmados en un volumen del disco (ADR-010)
      Uptime Kuma (solo 127.0.0.1:3001) revisa /health cada 20 s (EQ-06)
```

| Aspecto | Cómo está resuelto |
|---|---|
| Docker Compose (RC08) | [`docker-compose.despliegue.yml`](tecnologia/docker-compose.despliegue.yml): 2 instancias de la API detrás de Nginx (ADR-012), `restart` y healthcheck (ADR-013) |
| Seguridad | 80/443 abiertos solo a los rangos de IP de Cloudflare; SSH solo con clave (sin contraseña ni root) y fail2ban; actualizaciones de seguridad automáticas; secretos solo en el `.env` del servidor (600) |
| Despliegue continuo | [`cd.yml`](.github/workflows/cd.yml): cuando el CI termina en verde en `main`, entra por SSH como `deploy` (con la huella del servidor fija) y ejecuta [`desplegar.sh`](tecnologia/despliegue/desplegar.sh), que actualiza el repositorio al commit, reconstruye, verifica `/health` y vuelve a la versión anterior si no responde |
| Monitoreo | Uptime Kuma con 3 monitores (público y uno por instancia). Panel por túnel SSH: `ssh -i ~/.ssh/sga-admin.pem -L 3001:127.0.0.1:3001 ubuntu@<IP>` y http://localhost:3001 |
| Costo | Plan FREE de AWS (créditos); alerta de presupuesto de 40 USD/mes. Tras la evaluación final la instancia se detiene o se elimina |

Puesta en marcha del servidor desde cero: [`tecnologia/despliegue/`](tecnologia/despliegue/) y la
[guía de validación de 004](specs/004-despliegue/quickstart.md).

## Metodología SDD con Spec Kit

El proyecto se desarrolla con **Spec-Driven Development**: ninguna funcionalidad se programa sin
su especificación aprobada. Se usa [Spec Kit](https://github.com/github/spec-kit) con Claude Code,
y cada incremento sigue el flujo `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` →
`/speckit-tasks` → `/speckit-analyze` → `/speckit-implement`.

- **Constitución:** [`.specify/memory/constitution.md`](.specify/memory/constitution.md) (v1.6.0).
  Fija los principios no negociables (fidelidad a `docs/`, pruebas, seguridad) y registra cada
  desviación aprobada de `docs/` con su motivo.
- Cada incremento tiene su `spec.md` (historias trazadas a HU y RF, criterios de aceptación),
  `plan.md` (revisión de la constitución y desviaciones), `tasks.md` (tareas marcadas al
  completarse), el contrato OpenAPI, el modelo de datos y un quickstart.

| Incremento | Alcance | Especificación |
|---|---|---|
| **001** Flujo de solicitud | Registro y envío; conducto regular con firma Ed25519 por nivel; aprobación del almacén; despacho con bloqueo de stock; acta de recepción firmada; verificación de integridad; línea de tiempo y anulación | [spec](specs/001-flujo-solicitud/spec.md) · [plan](specs/001-flujo-solicitud/plan.md) · [tareas](specs/001-flujo-solicitud/tasks.md) · [OpenAPI](specs/001-flujo-solicitud/contracts/openapi.yaml) |
| **002** Documento firmado y PDF verificable | Documento oficial con sus sellos; revisión obligatoria antes de firmar; PDF firmado con código de verificación; PDF del acta; verificación de un PDF subido (AUTENTICO o ALTERADO) | [spec](specs/002-documento-firmado/spec.md) · [plan](specs/002-documento-firmado/plan.md) · [tareas](specs/002-documento-firmado/tasks.md) · [OpenAPI](specs/002-documento-firmado/contracts/openapi.yaml) |
| **003** Calidad final para el despliegue | E2E con Playwright en el CI; caché compartida en Redis; índices de la bandeja y estrategia de crecimiento de la base; cabeceras para CDN; HTTPS (cierra DT-02); EQ-05 con Lighthouse; CD por SSH | [spec](specs/003-calidad-final/spec.md) · [plan](specs/003-calidad-final/plan.md) · [tareas](specs/003-calidad-final/tasks.md) · [contratos](specs/003-calidad-final/contracts/) · [estrategia de la BD](tecnologia/backend/estrategia-crecimiento-bd.md) |
| **004** Despliegue en producción | EC2 con Docker Compose detrás de Cloudflare (Full strict); CD por SSH con vuelta atrás; Uptime Kuma y EQ-06; EQ-04, EQ-09 y estrés de 2 000 VU contra producción | [spec](specs/004-despliegue/spec.md) · [plan](specs/004-despliegue/plan.md) · [tareas](specs/004-despliegue/tasks.md) · [contratos](specs/004-despliegue/contracts/) |
| **005** COLOGE y aprobación automática | Autorización del COLOGE para material de guerra o monto alto (HU04); aprobación automática de intendencia de bajo riesgo (HU06); reglas y umbrales en la configuración (ADR-008) | [spec](specs/005-cologe-aprobacion/spec.md) · [plan](specs/005-cologe-aprobacion/plan.md) · [tareas](specs/005-cologe-aprobacion/tasks.md) · [contrato](specs/005-cologe-aprobacion/contracts/api.md) |

## Evidencias de calidad

Los escenarios EQ-01 a EQ-09 de
[`docs/`](docs/01-analisis-de-sistema/08-escenarios-atributos-calidad.md) se validan con pruebas.
El detalle, con el resultado y si cumple, está en [`evidencias/README.md`](evidencias/README.md).

| Escenario | Resultado | Estado |
|---|---|---|
| EQ-01 Seguridad | 851 de 851 casos de control de acceso correctos, con el COLOGE y la aprobación automática (005) | ✅ |
| EQ-02 Integridad | 11 de 11 alteraciones detectadas; PDF auténtico → AUTENTICO, con un byte cambiado → ALTERADO | ✅ |
| EQ-03 Consistencia del inventario | Despachos simultáneos sin diferencias de stock | ✅ |
| EQ-04 Rendimiento (k6) | Producción, 20 usuarios: p95 de 369 ms y 0,02 % de errores. 003 en local: 40,4 ms con Redis, 33,0 ms con caché en memoria y 687 ms sin caché (objetivo < 2 s) | ✅ |
| EQ-05 Usabilidad (Lighthouse, modo celular) | Inicio de sesión, registro y bandeja: 100 en accesibilidad y 100 en buenas prácticas por HTTPS; formulario de 3 campos (máximo 5) | ✅ |
| EQ-06 Disponibilidad (producción, Uptime Kuma) | 3 de 3 caídas de la API recuperadas solas en 3,4 a 4,6 s (objetivo < 1 min); el sitio público no dejó de responder | ✅ |
| EQ-07 Mantenibilidad | pytest (98 % de cobertura), Jest 254 pruebas en el frontend (100 % de líneas), Jest + Supertest 30 pruebas de reglas de negocio por la API, Ruff y ESLint sin errores | ✅ |
| EQ-08 Trazabilidad | Flujo de material de guerra con el COLOGE (005): 100 % de los pasos con usuario, rol, órgano y fecha | ✅ |
| EQ-09 Escalabilidad (k6, 2 instancias) | Producción, 40 usuarios: p95 de 194 ms con 2 instancias y 213 ms con 1, 0 % de errores. 003 en local: 55,9 ms con Redis compartido | ✅ |
| E2E en el navegador (Playwright) | 10 de 10 (005): flujo completo, autorización del COLOGE, aprobación automática, aislamiento entre Divisiones y cabeceras de caché | ✅ |
| Estrés hasta 2 000 VU (k6, producción) | Corrida completa con 2 000 VU. p95 de 204 ms (50 VU), 962 ms (200), 4,0 s (500), 10,7 s (1 000) y 15,4 s (2 000). Punto de quiebre entre 200 y 500 VU (~150 peticiones/s, CPU). Errores solo con 2 000 VU (10,95 %, límite de descriptores de archivo) | ✅ [detalle](evidencias/ESTRES/produccion/README.md) |

### Cómo correr las pruebas

```bash
# Backend (requiere DATABASE_URL_TEST en tecnologia/.env y la base de docker compose)
cd tecnologia/backend
python -m venv .venv && source .venv/Scripts/activate   # en Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
ruff check . && pytest --cov

# Frontend
cd tecnologia/frontend && npm run lint && npx tsc --noEmit && npm run test:cov

# E2E en el navegador (Playwright, con docker compose levantado)
cd tecnologia/pruebas/e2e && npm ci && npx playwright install chromium
CONTRASENA_DEMO=<CONTRASENA_DEMO> npx playwright test                    # http://localhost:8080
CONTRASENA_DEMO=<CONTRASENA_DEMO> E2E_URL=https://localhost:8443 npx playwright test

# EQ-05 con Lighthouse en modo celular (reportes en evidencias/EQ-05)
CONTRASENA_DEMO=<CONTRASENA_DEMO> E2E_URL=https://localhost:8443 node lighthouse/medir-eq05.mjs

# Reglas de negocio por la API (Jest + Supertest, con docker compose levantado)
cd tecnologia/pruebas/jest-api && npm ci && CONTRASENA_DEMO=<CONTRASENA_DEMO> npm run test:cov

# API desde fuera del proceso (Postman/Newman)
cd tecnologia/pruebas && npx newman run postman/sga-001.postman_collection.json \
  -e postman/local.postman_environment.json --env-var contrasena=<CONTRASENA_DEMO>

# Carga y escalabilidad (k6), desde tecnologia/pruebas
k6 run -e CONTRASENA=<CONTRASENA_DEMO> k6/eq04_rendimiento.js     # EQ-04 rendimiento
k6 run -e CONTRASENA=<CONTRASENA_DEMO> k6/eq09_escalabilidad.js   # EQ-09 (con docker compose up -d --scale api=2 api)
k6 run -e CONTRASENA=<CONTRASENA_DEMO> k6/estres_2000.js          # estrés progresivo hasta 2 000 VU
# Contra producción: -e BASE_URL=https://sga.bluescreen404.me (y -e DESCARTAR_CUERPOS=1 en el estrés)
bash k6/medir-eq04-003.sh    # (desde tecnologia/: bash pruebas/k6/medir-eq04-003.sh) EQ-04 con Redis, memoria y sin caché
```

Las pruebas de k6 y Newman crean solicitudes; al terminar, `docker compose down -v && docker compose up -d`
deja la base limpia.

El backend se prueba con **pytest** porque es Python (ADR-011); **Jest** se usa en el frontend.
GitHub Actions ([`ci.yml`](.github/workflows/ci.yml)) ejecuta lint y pruebas en cada push y cada
pull request (backend con PostgreSQL y Redis, frontend y la suite E2E contra Docker Compose) y
publica los reportes de cobertura y de Playwright. El despliegue continuo
([`cd.yml`](.github/workflows/cd.yml)) corre cuando el CI termina en verde en `main` y actualiza
producción por SSH (ver [Producción](#producción) y el
[contrato del CD](specs/004-despliegue/contracts/despliegue-cd.md)). Usa los secretos `SSH_HOST`,
`SSH_USUARIO`, `SSH_CLAVE_PRIVADA` y `SSH_HUELLA_HOST`; sin ellos, omite el despliegue y termina en
verde.

## Demostración del flujo completo

Con la base limpia y desde http://localhost:8080:

1. `oficial.bim11` registra una solicitud de intendencia de más de S/ 500 y la envía.
2. `oficial.bim11` envía otra de material de guerra: tras la conformidad la firma `jlog.cologe` y
   luego `jalm.smge` (RN03). Una de intendencia de hasta S/ 500 queda aprobada automáticamente con
   la conformidad, y la línea de tiempo explica la regla (RN04).
3. `cmdte.bim11` revisa el documento oficial y firma el visto bueno.
4. `jlog.2de` intenta abrirla: no la ve (aislamiento por órgano).
5. `jlog.1de` firma la conformidad y `jalm.sinte` la aprobación del almacén.
6. `almacenero.sinte` despacha; el stock se descuenta.
7. `oficial.bim11` firma el acta de recepción con una diferencia.
8. Se descarga el PDF y se verifica en `/verificar`: AUTENTICO; con un byte cambiado, ALTERADO.
9. La línea de tiempo muestra cada paso con usuario, rol, órgano y fecha.

## Estado y pendientes

- [x] Sprint 1: análisis, arquitectura, diseño y modelo C4 (`docs/`).
- [x] Incremento 001: flujo principal de abastecimiento.
- [x] Incremento 002: documento firmado y PDF verificable (cierra la desviación DT-01).
- [x] Incremento 003: E2E con Playwright, caché compartida en Redis, índices de la bandeja,
  cabeceras para CDN, HTTPS (cierra DT-02), EQ-05 con Lighthouse y CD por SSH.
- [x] Incremento 004: despliegue en producción en https://sga.bluescreen404.me con CD por SSH,
  Uptime Kuma (EQ-06) y pruebas de carga contra producción.
- [x] Incremento 005: autorización del COLOGE y aprobación automática, con las reglas en la
  configuración.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| [`docs/`](docs/) | Sprint 1: análisis, arquitectura, diseño y C4 (solo lectura) |
| [`docs-sprint2/`](docs-sprint2/) | Sprint 2: actividades y entregables, SOLID y patrones |
| [`specs/`](specs/) | Especificaciones SDD de cada incremento |
| [`tecnologia/`](tecnologia/) | Código: `backend/`, `frontend/`, `nginx/`, `pruebas/` (Postman, k6 y `e2e/` con Playwright y Lighthouse), `docker-compose.yml`, `docker-compose.despliegue.yml` y `despliegue/` (scripts del servidor) |
| [`evidencias/`](evidencias/) | Resultados de los escenarios de calidad (las carpetas `produccion/` y `DESPLIEGUE/` son de 004) |
| [`img/`](img/) | Organigrama y diagramas (PNG), con sus fuentes en `img/fuentes-svg/` |
