# Feature Specification: Calidad final para el despliegue

**Feature Branch**: `003-calidad-final`

**Created**: 2026-11-29

**Status**: Draft

**Input**: User description: "Preparar el SGA para el despliegue final y los criterios de
evaluación del trabajo final: (a) pruebas End to End con Playwright del flujo completo en el
navegador (registro, firmas de los cuatro niveles con la revisión del documento, despacho, acta con
diferencia, descarga del PDF y verificación auténtico/alterado, aislamiento entre Divisiones y
bloqueo del COLOGE), integradas al CI; (b) caché compartida con Redis para que todas las instancias
de la API compartan el catálogo, con invalidación definida y la opción de desactivarla, manteniendo
la interfaz de caché actual; (c) escalabilidad de la base de datos: el índice propuesto para la
bandeja con su migración, revisión del pool de conexiones y un documento con la estrategia de
crecimiento (índices, particionado del historial, réplicas de lectura); (d) escalabilidad del
frontend: build estático con nombres con huella y cabeceras de caché listas para una CDN; (e)
medición de usabilidad EQ-05 con Lighthouse (CLI) guardando el reporte en evidencias/EQ-05; (f) un
workflow de CD en GitHub Actions que construya las imágenes y despliegue por SSH en un servidor con
Docker Compose, que se active solo si existen los secretos del servidor (si no existen, debe
omitirse sin fallar)."

## Fuente de verdad y conflictos con el pedido

Según la constitución (principio I), `docs/` prevalece sobre el pedido; los conflictos se reportan
aquí y no se resuelven en silencio. Este incremento no agrega reglas de negocio: valida el flujo de
001 y 002 de punta a punta en el navegador, mide **EQ-04, EQ-05 y EQ-09** (los dos últimos con la
herramienta y la medida de `docs/`), prepara el escalamiento (AC04, AC09) y el despliegue con
Docker Compose (ADR-012, ADR-013) y, por ser el incremento que configura el despliegue, **cierra la
desviación temporal DT-02 (HTTPS, AC01)**, como exige la constitución v1.3.0.

| # | Pedido original | Lo que fija `docs/` | Cómo queda en esta especificación |
|---|---|---|---|
| C1 | "Firmas de los cuatro niveles" y "bloqueo del COLOGE" | El conducto regular tiene visto bueno, conformidad, autorización del COLOGE y aprobación (ADR-007); el COLOGE aún no está implementado y el sistema rechaza esas solicitudes (constitución, alcance del MVP) | Las cuatro firmas del flujo vigente son: visto bueno del comandante, conformidad de la División, aprobación del jefe de almacén y acta del oficial de logística. La prueba E2E comprueba además que una solicitud que exige al COLOGE queda **bloqueada** al enviarla, sin omitir ese nivel |
| C2 | Caché compartida con Redis | `docs/` no define caché; el C4 nivel 2 no tiene un contenedor de caché. La constitución (VIII) admite una caché si el plan describe qué se cachea, su invalidación y su efecto medido en EQ-04, y un contenedor nuevo es una desviación del C4 | Se añade un servicio de caché compartida **opcional y desactivable**; la API sigue sin estado de sesión (ADR-006, ADR-012). La desviación se aprueba con una enmienda de la constitución justificada por EQ-09 (varias instancias deben ver el mismo catálogo) y se mide en EQ-04 con y sin ella |
| C3 | EQ-05 "con Lighthouse (CLI)" | EQ-05: Lighthouse en modo celular sobre tres pantallas (inicio de sesión, registro y bandeja), ≥ 80 en accesibilidad y buenas prácticas, máximo 5 campos | Se usa Lighthouse por línea de comandos, que ejecuta las mismas auditorías que Chrome DevTools, con la emulación de celular y las tres pantallas de `docs/` |
| C4 | Despliegue por SSH en un servidor | Despliegue con Docker Compose (ADR-012); AC01 exige HTTPS; DT-02 debe cerrarse junto con el despliegue | El despliegue usa el mismo Docker Compose y sirve la aplicación **por HTTPS**; HTTP solo redirige a HTTPS fuera del entorno local |
| C5 | Pruebas E2E con Playwright | `docs/` no define pruebas del navegador; EQ-08 es una E2E "a través de la API" con pytest | Las pruebas del navegador son un **complemento**, como la colección Postman: pytest sigue siendo la fuente de verdad de la lógica y de EQ-08. Se registra como ampliación en la constitución |
| C6 | Estrategia de crecimiento con particionado y réplicas | ADR-003 (PostgreSQL con transacciones), RF06 (los movimientos no se modifican), RN07 (auditoría en la misma transacción) | El documento de estrategia **propone** y no implementa el particionado ni las réplicas; ninguna propuesta puede romper la inmutabilidad, la cadena de auditoría ni la lectura del stock dentro de la transacción |

## Clarifications

### Session 2026-11-29

Preguntas respondidas por el flujo autónomo con la opción más simple que respeta `docs/` (por
encargo de la autora):

- Q: ¿Cuáles son las "firmas de los cuatro niveles" que recorre la prueba del navegador, si el
  COLOGE aún no está implementado? → A: Visto bueno del comandante, conformidad de la División,
  aprobación del jefe de almacén y acta del oficial de logística; el nivel del COLOGE no se omite:
  la prueba confirma que el envío de una solicitud que lo exige queda bloqueado (C1).
- Q: ¿Cómo se cierra DT-02 sin romper el entorno local? → A: Nginx sirve siempre HTTPS (puerto 443
  del contenedor) con el certificado montado o, si no hay, con uno autofirmado generado al
  arrancar; en el entorno local HTTP sigue respondiendo (DT-02 lo permite solo ahí) y en el
  despliegue HTTP redirige a HTTPS mediante una variable de entorno.
- Q: ¿Qué hace la API si la caché compartida falla y cómo se invalida? → A: Si falla, calcula el
  valor desde la base de datos (no cae a la caché en memoria) y registra una advertencia; las
  claves llevan prefijo y versión, vencen a los 300 s, se borran todas al cargar los seeds del
  catálogo y con una orden manual.
- Q: ¿Cómo llegan las imágenes al servidor y cuándo se despliega? → A: El pipeline de despliegue
  corre después de que el CI termina en verde en la rama principal, construye las imágenes en
  GitHub Actions y las copia por SSH (`docker save | docker load`), sin registro de imágenes ni
  credenciales extra en el servidor; luego ejecuta Docker Compose sin reconstruir.
- Q: ¿Dónde corren la suite del navegador y Lighthouse? → A: La suite del navegador corre solo con
  Chromium, localmente y en un job propio del CI contra Docker Compose; Lighthouse se ejecuta
  localmente contra Docker Compose (no en el CI) y su reporte se versiona en `evidencias/EQ-05`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Probar el flujo completo en el navegador (Priority: P1)

La desarrolladora (y el docente que evalúa) ejecuta una sola orden y ve cómo un navegador real
recorre el flujo del SGA tal como lo usarían las personas: el oficial de logística registra y envía
una solicitud; el comandante, el jefe de logística de la División y el jefe de almacén la firman
después de revisar el documento; el almacenero la despacha; el oficial firma el acta con una
diferencia; se descarga el PDF y se verifica (auténtico) y una copia alterada (alterado). La misma
ejecución comprueba que un usuario de otra División no ve la solicitud y que una solicitud que exige
al COLOGE queda bloqueada. Corre también en el pipeline de integración continua.

**Why this priority**: es la prueba más cercana a la evaluación final: demuestra que la interfaz,
la API, la base de datos y el almacenamiento de documentos funcionan juntos.

**Independent Test**: con el sistema levantado y los datos de demostración cargados, se ejecuta la
suite del navegador; termina en verde y deja un reporte con capturas de cada paso.

**Acceptance Scenarios**:

1. **Dado** el sistema levantado con datos de demostración, **Cuando** se ejecuta la suite, **Entonces**
   el oficial de BIM-11 registra una solicitud de intendencia, la envía y la solicitud queda
   "Pendiente de visto bueno".
2. **Dada** esa solicitud, **Cuando** el comandante de BIM-11, el jefe de logística de la 1.ª
   División y el jefe del almacén de Intendencia la firman, **Entonces** en cada firma la casilla
   "He revisado el documento" es obligatoria antes de confirmar, y después de las tres firmas el
   documento muestra tres sellos y la solicitud queda "Aprobada".
3. **Dada** la solicitud aprobada, **Cuando** el almacenero la despacha y el oficial firma el acta
   registrando una cantidad recibida menor que la despachada y una observación, **Entonces** el acta
   muestra la diferencia y su sello, y la solicitud queda "Recibida".
4. **Dada** la solicitud recibida, **Cuando** se descarga su PDF y se sube en la pantalla de
   verificación, **Entonces** el resultado es AUTÉNTICO; **y cuando** se sube una copia con un byte
   cambiado, **Entonces** el resultado es ALTERADO.
5. **Dada** esa solicitud de la 1.ª División, **Cuando** el jefe de logística de la 2.ª División
   abre su bandeja o la dirección del detalle, **Entonces** no la ve ("no encontrada").
6. **Dada** una solicitud de material de guerra de monto alto, **Cuando** el oficial la envía,
   **Entonces** ve el aviso de que requiere autorización del COLOGE y la solicitud sigue en
   borrador.
7. **Dado** un cambio enviado al repositorio, **Cuando** corre el pipeline, **Entonces** la suite del
   navegador se ejecuta contra el sistema levantado con Docker Compose, y su resultado y su reporte
   quedan como artefacto; si falla, el pipeline queda en rojo.

---

### User Story 2 - Todas las instancias comparten el catálogo (Priority: P1)

Cuando la API corre en varias instancias detrás del balanceador (EQ-09), todas leen el catálogo
(ítems, órganos y almacenes) de una caché compartida, en lugar de que cada una tenga la suya. Si el
catálogo cambia, la caché se invalida y todas las instancias ven el cambio a la vez. La caché puede
desactivarse por configuración, y si el servicio de caché no responde, la API sigue funcionando
leyendo de la base de datos.

**Why this priority**: con varias instancias, una caché por proceso entrega datos distintos según la
instancia que atienda; la caché compartida mantiene la mejora de EQ-04 sin esa inconsistencia.

**Independent Test**: con dos instancias de la API, se carga el catálogo, se invalida la caché y se
comprueba que ambas instancias responden igual; se apaga el servicio de caché y la bandeja sigue
respondiendo.

**Acceptance Scenarios**:

1. **Dadas** dos instancias de la API con la caché compartida activa, **Cuando** una instancia lee el
   catálogo, **Entonces** la otra encuentra esos datos en la caché sin consultar la base de datos.
2. **Dado** un catálogo en caché, **Cuando** se ejecuta la invalidación definida, **Entonces** la
   siguiente lectura de cualquier instancia obtiene los datos al día de la base de datos.
3. **Dada** la caché desactivada por configuración, **Cuando** se consulta el catálogo, **Entonces**
   cada lectura va a la base de datos y el sistema funciona igual.
4. **Dado** el servicio de caché detenido, **Cuando** un usuario abre su bandeja, **Entonces** la
   bandeja responde con los datos de la base de datos y no muestra un error.
5. **Dado** el código que usa la caché, **Cuando** se cambia de la caché en memoria a la compartida,
   **Entonces** los casos de uso del catálogo no cambian: la caché se elige al armar las
   dependencias.

---

### User Story 3 - Medir EQ-04, EQ-05 y EQ-09 con evidencia (Priority: P1)

La desarrolladora repite la prueba de rendimiento EQ-04 con y sin la caché compartida, mide la
usabilidad EQ-05 en las tres pantallas que indica `docs/` en modo celular, y deja los reportes y el
resumen actualizado en la carpeta de evidencias.

**Why this priority**: un atributo de calidad sin evidencia no está validado (principio VII) y EQ-05
era el único escenario sin medición formal.

**Independent Test**: se ejecutan las mediciones y la carpeta de evidencias contiene los reportes de
EQ-05 (uno por pantalla) y de EQ-04 (con y sin caché compartida), y el resumen indica si cumple cada
meta.

**Acceptance Scenarios**:

1. **Dado** el sistema levantado, **Cuando** se audita en modo celular el inicio de sesión, el
   registro de solicitud y la bandeja, **Entonces** se guarda un reporte por pantalla y cada una
   obtiene 80 o más en accesibilidad y en buenas prácticas.
2. **Dado** el sistema con la caché compartida activa y luego desactivada, **Cuando** se simulan 20
   usuarios durante 5 minutos con la mezcla de EQ-04, **Entonces** se guardan ambos resúmenes y el
   p95 es menor a 2 s.
3. **Dado** el resumen de evidencias, **Cuando** se lee, **Entonces** incluye EQ-05, los resultados
   con la caché compartida y el resultado de la suite del navegador.

---

### User Story 4 - La base de datos y el frontend preparados para crecer (Priority: P2)

La bandeja deja de recorrer toda la tabla de solicitudes al crecer: se crean los índices que
recomendó el análisis de 001 mediante una migración versionada. El tamaño del pool de conexiones se
ajusta y se documenta según el número de instancias. Un documento explica cómo crecer más adelante
(índices, particionado del historial y réplicas de lectura). El frontend se construye como archivos
estáticos con huella en el nombre y con cabeceras de caché adecuadas para servirlos desde una CDN.

**Why this priority**: no cambia lo que ve el usuario, pero evita que el rendimiento se degrade con
el volumen de datos y deja una ruta de crecimiento documentada para la evaluación.

**Independent Test**: con miles de solicitudes de una unidad, el plan de ejecución de la bandeja usa
el índice nuevo; las respuestas del frontend traen las cabeceras de caché esperadas.

**Acceptance Scenarios**:

1. **Dada** una base con miles de solicitudes de una unidad, **Cuando** se pide la primera página de
   su bandeja, **Entonces** la consulta usa un índice y no recorre toda la tabla.
2. **Dada** la migración nueva, **Cuando** se aplica y se revierte, **Entonces** el esquema queda
   igual que antes y ningún dato se pierde.
3. **Dados** N instancias de la API, **Cuando** se calcula la suma de sus conexiones máximas,
   **Entonces** no supera el límite de conexiones de la base de datos, y el documento lo explica.
4. **Dado** el frontend construido, **Cuando** se pide un archivo con huella, **Entonces** la
   respuesta permite cachearlo un año como inmutable; **y cuando** se pide la página principal,
   **Entonces** la respuesta obliga a revalidarla.
5. **Dado** el documento de estrategia de crecimiento, **Cuando** se revisa, **Entonces** cubre
   índices, particionado del historial y réplicas de lectura, cada uno con su disparador (cuándo
   aplicarlo) y sus restricciones según `docs/`.

---

### User Story 5 - Desplegar automáticamente en un servidor (Priority: P2)

Cuando se integra un cambio en la rama principal y el repositorio tiene configurados los datos del
servidor, el pipeline de despliegue construye las imágenes y actualiza el sistema en el servidor con
Docker Compose, servido por HTTPS. Si los datos del servidor no están configurados, el despliegue se
omite y el pipeline no falla.

**Why this priority**: deja el sistema listo para la demo en un servidor y cierra DT-02, pero el
sistema ya funciona localmente sin él.

**Independent Test**: sin los secretos del servidor, el pipeline termina en verde con el despliegue
marcado como omitido; con un servidor configurado, la aplicación responde por HTTPS después del
despliegue.

**Acceptance Scenarios**:

1. **Dado** un repositorio sin los secretos del servidor, **Cuando** se integra un cambio en la rama
   principal, **Entonces** se construyen las imágenes, el paso de despliegue se omite con un mensaje
   claro y el pipeline termina en verde.
2. **Dado** un repositorio con los secretos del servidor, **Cuando** se integra un cambio en la rama
   principal, **Entonces** el servidor recibe la versión nueva, la levanta con Docker Compose y su
   verificación de estado responde por HTTPS.
3. **Dado** el sistema desplegado, **Cuando** alguien entra por HTTP, **Entonces** es redirigido a
   HTTPS.
4. **Dado** el pipeline de despliegue, **Cuando** se revisan sus archivos y sus registros,
   **Entonces** no contienen credenciales, claves ni contraseñas.

---

### Edge Cases

- **Caché compartida no disponible al arrancar o durante la operación**: la API arranca y responde
  leyendo de la base de datos; reintenta la caché más tarde sin bloquear las peticiones.
- **Datos en caché con un formato antiguo** (después de un despliegue que cambia las entidades): las
  claves llevan una versión; una versión nueva no lee entradas antiguas.
- **Invalidación mientras otra instancia calcula**: en el peor caso una instancia vuelve a escribir
  un valor recién leído de la base; el tiempo de vida limita cualquier dato desactualizado a 300 s.
- **El `docker compose` del CI tarda en estar listo**: la suite del navegador espera a que la
  verificación de estado responda antes de empezar, con un tiempo máximo.
- **Datos de demostración ya usados**: la suite crea sus propias solicitudes y no depende de su
  número ni de su orden; puede ejecutarse varias veces sobre la misma base.
- **Una pantalla de Lighthouse por debajo de 80**: se corrige la causa o se registra como no
  cumplida con su motivo; no se ocultan resultados.
- **Despliegue con algunos secretos pero no todos**: se trata como "no configurado" y se omite,
  indicando cuáles faltan por su nombre (nunca su valor).
- **Despliegue fallido en el servidor**: si la verificación de estado no responde en 60 s, el
  pipeline vuelve a levantar las imágenes anteriores (guardadas con la etiqueta `anterior`) y
  queda en rojo.
- **Certificado HTTPS ausente en el servidor**: el sistema arranca con un certificado autofirmado
  generado en el servidor, para no quedar en HTTP.

## Requirements *(mandatory)*

### Functional Requirements

**Pruebas del flujo en el navegador**

- **FR-001**: El repositorio DEBE incluir una suite de pruebas del navegador que recorra el flujo del
  User Story 1 (registro, envío, tres firmas con la revisión del documento, despacho, acta con
  diferencia, descarga del PDF, verificación AUTÉNTICO y ALTERADO).
- **FR-002**: La suite DEBE comprobar el aislamiento entre Divisiones (un usuario de la 2.ª División
  no ve una solicitud de la 1.ª: ni en la bandeja ni por la dirección directa) y el bloqueo del
  envío de una solicitud que requiere al COLOGE.
- **FR-003**: La suite DEBE usar solo las pantallas de la aplicación (sin llamar a la API por fuera
  del navegador para avanzar el flujo), crear sus propios datos y poder repetirse sobre la misma
  base.
- **FR-004**: El pipeline de integración continua DEBE ejecutar la suite contra el sistema levantado
  con Docker Compose, en un job propio y solo con Chromium, y publicar su reporte como artefacto;
  un fallo deja el pipeline en rojo.

**Caché compartida**

- **FR-005**: El sistema DEBE poder usar una caché compartida por todas las instancias de la API para
  los mismos datos que hoy cachea (ítems activos por categoría, órganos y almacenes), con el mismo
  tiempo de vida de 300 s.
- **FR-006**: La caché compartida DEBE ofrecer las mismas operaciones que la caché actual (obtener o
  calcular, invalidar una clave o todas), de modo que los casos de uso no cambien.
- **FR-007**: La invalidación DEBE estar definida: vence por tiempo de vida, se invalida todo el
  catálogo al cargar los datos del catálogo y existe una orden para invalidarla a mano.
- **FR-008**: La caché DEBE poder desactivarse por configuración y elegirse entre memoria y
  compartida; sin configuración de la caché compartida, el sistema usa la caché en memoria actual.
- **FR-009**: Si la caché compartida falla, la API DEBE responder leyendo de la base de datos (sin
  caer a la caché en memoria) y registrar una advertencia, sin devolver un error al usuario. Las
  claves DEBEN llevar un prefijo y una versión del formato.
- **FR-010**: La caché NO DEBE guardar estado de sesión ni datos de solicitudes, firmas o stock.

**Base de datos**

- **FR-011**: Una migración versionada y reversible DEBE crear los índices de la bandeja por unidad,
  por Gran Unidad y por almacén ordenados por fecha de creación descendente.
- **FR-012**: El tamaño del pool de conexiones DEBE ser configurable y su valor por defecto DEBE
  permitir al menos 2 instancias de la API sin superar el límite de conexiones de la base de datos.
- **FR-013**: El repositorio DEBE incluir un documento de estrategia de crecimiento de la base de
  datos (índices, particionado del historial y réplicas de lectura), fuera de `docs/`, con el
  disparador de cada medida y su compatibilidad con ADR-003, ADR-005, RF06 y RN07.

**Frontend**

- **FR-014**: El build del frontend DEBE producir archivos estáticos con huella en el nombre para el
  código y los estilos.
- **FR-015**: Los archivos con huella DEBEN servirse con una cabecera que permita cachearlos un año
  como inmutables; la página principal y las rutas de la aplicación, con una cabecera que obligue a
  revalidarlas; y las respuestas de la API no deben poder cachearse en una CDN compartida.

**Usabilidad**

- **FR-016**: Se DEBE auditar con Lighthouse en modo celular el inicio de sesión, el registro de
  solicitud y la bandeja, y guardar un reporte por pantalla en `evidencias/EQ-05`. La medición es
  local, contra Docker Compose; no corre en el CI.

**Despliegue continuo**

- **FR-017**: Un pipeline de despliegue DEBE construir las imágenes de la API y del frontend
  después de que el CI termine en verde en la rama principal, y copiarlas al servidor por SSH sin
  usar un registro de imágenes.
- **FR-018**: El pipeline DEBE desplegar por SSH en un servidor con Docker Compose solo si existen
  todos los secretos del servidor; si falta alguno, DEBE omitir el despliegue sin fallar e indicar
  cuáles faltan.
- **FR-019**: El sistema DEBE servirse por HTTPS con el certificado montado o, si no hay, con uno
  autofirmado generado al arrancar; en el despliegue HTTP DEBE redirigir a HTTPS, y solo en el
  entorno local puede seguir respondiendo por HTTP (cierre de DT-02).
- **FR-020**: Ningún archivo versionado ni registro del pipeline DEBE contener credenciales, claves o
  contraseñas; llegan por los secretos del repositorio o el `.env` del servidor.

**Evidencias**

- **FR-021**: Se DEBE repetir EQ-04 con la caché compartida activa y desactivada y actualizar
  `evidencias/README.md` con EQ-05, los resultados con la caché compartida y el resultado de la suite
  del navegador.

### Key Entities *(include if feature involves data)*

- **Entrada de caché del catálogo**: clave con versión y tipo (ítems por categoría, órgano,
  almacén por categoría, almacén), valor serializado y tiempo de vida. No es dato de negocio: se
  puede borrar en cualquier momento sin perder información.
- **Índices de la bandeja**: estructuras de la base de datos sobre las solicitudes; no cambian los
  datos.
- **Reporte de evidencia**: archivo de Lighthouse, de k6 o de la suite del navegador guardado en
  `evidencias/`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La suite del navegador recorre el flujo completo y los casos de aislamiento y COLOGE
  con 100 % de pasos aprobados, en menos de 5 minutos, localmente y en el pipeline.
- **SC-002**: Con dos instancias, el 100 % de las lecturas del catálogo después de una invalidación
  devuelven los datos al día en ambas instancias.
- **SC-003**: Con el servicio de caché detenido, el 100 % de las peticiones de la bandeja responden
  correctamente.
- **SC-004**: EQ-04 con la caché compartida: con 20 usuarios simultáneos, el 95 % de las respuestas
  tarda menos de 2 s y los errores son menos del 1 %.
- **SC-005**: EQ-05: las tres pantallas obtienen 80 o más en accesibilidad y en buenas prácticas en
  modo celular, y el formulario de registro tiene como máximo 5 campos.
- **SC-006**: La primera página de la bandeja de una unidad con 10 000 solicitudes usa un índice y no
  recorre la tabla completa.
- **SC-007**: El 100 % de los archivos con huella se sirven cacheables por un año y la página
  principal nunca se sirve cacheada sin revalidar.
- **SC-008**: Sin los secretos del servidor, el pipeline de despliegue termina en verde con el paso
  omitido; ningún registro muestra un secreto.

## Assumptions

- Los usuarios, órganos e ítems de la demo son los de los seeds ficticios (RC13): BIM-11 y BIM-12 en
  la 1.ª División, BIM-21 y BIM-22 en la 2.ª.
- El catálogo solo cambia al cargar los seeds o por migraciones; no hay pantallas para editarlo, por
  eso la invalidación se ata a la carga del catálogo y a una orden manual.
- El servidor de despliegue tiene Docker y Docker Compose instalados y su `.env` lo crea la autora;
  el pipeline no lo genera.
- El certificado HTTPS puede ser autofirmado si no se configura uno emitido por una autoridad; para
  la demo académica es suficiente.
- La CDN no se contrata en este incremento: se dejan las cabeceras listas para que cualquier CDN
  respete la caché del origen.
- La autorización del COLOGE y la aprobación automática siguen fuera de alcance; la prueba solo
  confirma el bloqueo vigente.
- Uptime Kuma y EQ-06 no son parte de este incremento.
