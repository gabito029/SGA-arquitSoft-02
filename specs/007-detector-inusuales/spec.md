# Feature Specification: Detector de pedidos inusuales

**Feature Branch**: `007-detector-inusuales`

**Created**: 2026-12-15

**Status**: Draft

**Input**: User description: "Incremento 007 — Detector de pedidos inusuales (HU16, RF15, ADR-014).
Alcance: modelo Isolation Forest (scikit-learn) en el módulo Reglas, entrenado con un historial
ficticio realista agregado a los seeds; en el detalle de la solicitud, un aviso con el motivo en
lenguaje claro comparado con el promedio de esa unidad e ítem (por ejemplo "pide 5 veces más que el
promedio de su unidad para este ítem"); solo informa, nunca aprueba, rechaza ni bloquea; si no hay
modelo suficiente o falla, el sistema sigue igual sin aviso; el modelo corre dentro del servidor sin
servicios externos, se reentrena con un comando y se guarda en un volumen; pytest con casos normales
y anómalos; métrica de evaluación (precisión sobre un conjunto etiquetado de prueba) en
evidencias/IA/."

**Trazabilidad a `docs/`**: HU16 (Reglas), RF15 y ADR-014 de
`docs/01-analisis-de-sistema/`. Es el último incremento del Sprint 2 (constitución v1.8.1).

## Clarifications

### Session 2026-12-15

Por indicación de la autora (ausente), cada pregunta se respondió con la opción recomendada.

- Q: ¿El historial ficticio se carga como solicitudes reales o como un historial aparte que solo
  usa el detector? → A: **Como un historial aparte.** No crea solicitudes y no aparece en bandejas,
  resúmenes, paneles, auditoría ni EQ-01. Cargar cientos de solicitudes falsas alteraría esas
  pantallas, sus pruebas y los datos de producción.
- Q: ¿Qué roles ven el aviso de pedido inusual? → A: **Todos los que pueden abrir el detalle,
  salvo el oficial de logística** (el solicitante). Lo ven el comandante de la unidad, los jefes de
  logística de la Gran Unidad y del COLOGE, el jefe de almacén, el almacenero y el auditor. El
  aviso ayuda a quien revisa; mostrarlo al solicitante le permitiría ajustar el pedido justo debajo
  del umbral.
- Q: ¿Qué solicitudes reales se suman al historial cuando se reentrena el modelo? → A: **Solo las
  aprobadas o despachadas** (`APROBADA`, `DESPACHADA`, `RECIBIDA` o posteriores). Las rechazadas y
  anuladas no entran: pueden ser justamente las inusuales y deformarían lo que el modelo considera
  habitual.
- Q: ¿Cómo se construye el conjunto de prueba etiquetado para medir la precisión? → A: **Se genera
  aparte, con semilla fija.** Tiene pedidos normales del mismo generador del historial y pedidos
  inusuales inyectados (de 5 a 15 veces lo habitual en cantidad o en monto). Nunca se usa para
  entrenar.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Aviso de pedido inusual al revisar una solicitud (Priority: P1)

Como firmante del conducto regular, al abrir el detalle de una solicitud quiero ver un aviso cuando
alguno de sus ítems pide una cantidad o un monto fuera de lo habitual para esa unidad y ese ítem.
El aviso dice el motivo en lenguaje claro y con números, por ejemplo: "pide 5 veces más que el
promedio de su unidad para este ítem". Así reviso con más cuidado antes de firmar, sin que el
sistema decida por mí.

**Why this priority**: es el valor completo de HU16 y RF15. Sin el aviso visible, el detector no
sirve a nadie.

**Independent Test**: con el historial de prueba cargado y el modelo entrenado, se registra y envía
una solicitud que pide 10 veces la cantidad habitual de un ítem. El firmante abre el detalle y ve
el aviso con el motivo. Una solicitud con cantidades habituales no muestra ningún aviso. El
oficial de logística que la registró no ve el aviso.

**Acceptance Scenarios**:

1. **Given** el modelo entrenado y una unidad que suele pedir unas 40 raciones, **When** esa unidad
   envía una solicitud de 400 raciones y el firmante abre el detalle, **Then** ve un aviso en el
   ítem "Ración de campaña" con un motivo del estilo "pide 10 veces más que el promedio de su unidad
   para este ítem (promedio: 40; pedido: 400)".
2. **Given** el modelo entrenado, **When** una unidad envía una solicitud con cantidades parecidas a
   las de siempre, **Then** el detalle no muestra ningún aviso.
3. **Given** una solicitud con aviso, **When** el firmante firma o rechaza, **Then** el sistema
   acepta la decisión exactamente igual que si no hubiera aviso: el aviso no bloquea, no aprueba,
   no rechaza y no cambia el camino de aprobación.
4. **Given** una solicitud con aviso en dos de sus ítems, **When** se abre el detalle, **Then** cada
   uno de esos ítems muestra su propio motivo, y la solicitud muestra arriba un aviso general.

---

### User Story 2 - El sistema sigue igual si el detector no puede opinar (Priority: P2)

Como usuario del SGA, quiero que el registro, el envío, las firmas y el detalle de las solicitudes
funcionen igual aunque el detector no tenga un modelo, no tenga datos suficientes o falle.

**Why this priority**: el aviso es una ayuda. Nunca puede poner en riesgo el flujo principal, que
ya está en producción (DA01, integridad).

**Independent Test**: se borra el modelo guardado, o se fuerza un error del detector, y se recorre
el flujo completo de una solicitud. Todo funciona y no aparece ningún aviso ni ningún error.

**Acceptance Scenarios**:

1. **Given** que no hay modelo entrenado, **When** se envía una solicitud y se abre su detalle,
   **Then** el detalle no muestra aviso y el envío no tarda más que antes.
2. **Given** que el detector falla al evaluar, **When** se envía la solicitud, **Then** el envío se
   completa, la falla queda registrada en el log del servidor y el detalle no muestra aviso.
3. **Given** una unidad sin historial suficiente de un ítem, **When** envía una solicitud de ese
   ítem, **Then** no hay aviso para ese ítem, salvo que la comparación pueda hacerse con el promedio
   general del ítem (ver FR-006).

---

### User Story 3 - Reentrenar el modelo y medir su calidad (Priority: P3)

Como responsable técnico, quiero reentrenar el modelo con un comando dentro del servidor, que el
modelo quede guardado de forma persistente y que haya una medida de su calidad sobre un conjunto de
prueba etiquetado. Así sé cuánto confiar en los avisos y puedo actualizarlo cuando crezca el
historial.

**Why this priority**: sin reentrenamiento el modelo envejece, y sin una métrica no se puede
justificar el uso de IA en el informe.

**Independent Test**: se ejecuta el comando de reentrenamiento, se reinicia el servicio y el modelo
sigue disponible. Se ejecuta la evaluación y queda un informe con la precisión en
`evidencias/IA/`.

**Acceptance Scenarios**:

1. **Given** el historial cargado, **When** se ejecuta el comando de reentrenamiento, **Then** se
   guarda un modelo nuevo con su fecha, la cantidad de registros usados y su versión, y el comando
   lo informa al terminar.
2. **Given** un modelo guardado, **When** se reinician los contenedores de la API, **Then** el
   modelo sigue disponible sin volver a entrenar.
3. **Given** un conjunto de prueba con pedidos etiquetados como normales e inusuales, **When** se
   ejecuta la evaluación, **Then** se genera un informe con la precisión, la exhaustividad y la
   matriz de confusión, y la precisión alcanza el mínimo de SC-003.

---

### Edge Cases

- **Ítem nunca pedido por la unidad**: no hay promedio propio. Se compara con el promedio general
  del ítem si existe (FR-006). Si tampoco existe, no hay aviso.
- **Cantidad mucho menor que la habitual**: no es un riesgo de abuso. Solo se avisa de cantidades o
  montos **mayores** de lo habitual.
- **Cantidad del pedido igual a cero o negativa**: no puede pasar, porque el registro ya la
  rechaza.
- **Ítem desactivado después de entrenar**: el detector no falla. Evalúa con lo que tiene o no
  avisa.
- **Reentrenamiento mientras la API atiende**: las solicitudes siguen usando el modelo anterior
  hasta que el nuevo esté guardado completo. Nunca se lee un modelo a medio escribir.
- **Modelo guardado corrupto o de una versión incompatible**: se trata como "sin modelo"; queda una
  advertencia en el log y no hay aviso.
- **Varias réplicas de la API**: todas usan el mismo modelo guardado.
- **Solicitud enviada antes de que existiera el detector**: no tiene aviso. No se reevalúan las
  solicitudes antiguas.
- **El modelo marca un pedido pero la comparación con el promedio no supera el umbral de
  diferencia**: no se muestra el aviso. Todo aviso tiene que tener un motivo explicable en números
  (FR-004).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema DEBE evaluar cada ítem de una solicitud al **enviarla** y marcar como
  inusuales los que piden una cantidad o un monto fuera de lo habitual para esa unidad y ese ítem
  (RF15).
- **FR-002**: La evaluación DEBE usar un modelo de detección de anomalías no supervisado
  (Isolation Forest, ADR-014), entrenado con el historial de pedidos.
- **FR-003**: El detalle de la solicitud DEBE mostrar, junto a cada ítem marcado, un aviso con su
  motivo, y un aviso general arriba si al menos un ítem está marcado. El aviso DEBE distinguirse
  visualmente como **informativo**, no como error ni como bloqueo.
- **FR-004**: El motivo DEBE estar en lenguaje claro y con números, comparando el pedido con el
  promedio de esa unidad para ese ítem. Ejemplo: "Pide 5 veces más que el promedio de su unidad
  para este ítem (promedio: 40; pedido: 200)". Si la diferencia está en el monto, se dice en soles.
  Un ítem marcado por el modelo solo muestra aviso si el pedido es al menos **3 veces** el promedio
  de referencia.
- **FR-005**: El aviso NO DEBE aprobar, rechazar, bloquear ni cambiar el camino de aprobación de
  una solicitud, ni impedir o condicionar ninguna firma.
- **FR-006**: Si la unidad tiene menos de **5** pedidos previos de un ítem, la comparación DEBE usar
  el promedio de todas las unidades para ese ítem, y el motivo lo dice ("frente al promedio de
  todas las unidades"). Si en total hay menos de 5 pedidos previos del ítem, no hay aviso para ese
  ítem.
- **FR-007**: Si no hay modelo, si el historial tiene menos de **200** líneas de pedido, o si el
  detector falla, el sistema DEBE seguir funcionando igual, sin aviso, y DEBE registrar la causa
  en el log del servidor.
- **FR-008**: El resultado de la evaluación (ítems marcados, motivos y versión del modelo) DEBE
  quedar guardado con la solicitud al enviarla. El detalle muestra siempre ese resultado, aunque el
  modelo se reentrene después.
- **FR-009**: El modelo DEBE correr dentro del servidor, sin enviar datos a servicios externos
  (ADR-014, DA07).
- **FR-010**: DEBE existir un comando para reentrenar el modelo con el historial disponible. El
  modelo DEBE guardarse en un almacenamiento persistente que sobreviva al reinicio y a la
  recreación de los contenedores, y que compartan todas las réplicas de la API.
- **FR-011**: Los datos de prueba DEBEN incluir un historial ficticio y realista de pedidos de las
  unidades de prueba, suficiente para entrenar el modelo (al menos 200 líneas de pedido) y con
  variación por unidad e ítem. Se guarda como un **historial aparte** que solo usa el detector: no
  crea solicitudes y no aparece en bandejas, resúmenes, paneles ni auditoría. Al reentrenar se
  suman las solicitudes reales aprobadas o despachadas; las rechazadas y las anuladas no entran.
- **FR-012**: DEBE existir una evaluación reproducible sobre un conjunto de prueba etiquetado, que
  calcule la precisión, la exhaustividad y la matriz de confusión, y deje un informe en
  `evidencias/IA/`. El conjunto se genera aparte, con semilla fija: pedidos normales del mismo
  generador del historial y pedidos inusuales inyectados (de 5 a 15 veces lo habitual). Nunca se
  usa para entrenar.
- **FR-013**: El aviso DEBE verse solo dentro del detalle de la solicitud y con el mismo control de
  acceso que el detalle. Lo ven todos los roles que pueden abrir ese detalle **salvo el oficial de
  logística**: para él, la respuesta no incluye la evaluación (EQ-01).
- **FR-014**: El detector DEBE vivir en el módulo Reglas (ADR-001 y ADR-014). Requerimientos lo usa
  a través de un puerto, sin depender de su implementación, igual que la regla de aprobación de
  005.

### Key Entities

- **Línea de pedido histórica**: un pedido pasado de una unidad. Tiene la unidad, el ítem, la
  cantidad, el monto, la fecha y su origen (historial de prueba o solicitud real). Es la base del
  entrenamiento y de los promedios. Está separada de las solicitudes.
- **Modelo del detector**: el modelo entrenado. Tiene su versión, la fecha de entrenamiento, la
  cantidad de líneas usadas y los promedios por unidad e ítem que se usan para el motivo.
- **Evaluación de una solicitud**: el resultado guardado al enviarla. Tiene los ítems marcados,
  el motivo de cada uno y la versión del modelo. Si no se pudo evaluar, queda sin evaluación.
- **Conjunto de prueba etiquetado**: pedidos marcados de antemano como normales o inusuales. Se usa
  solo para medir la calidad del modelo.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Con el historial de prueba, el 100 % de los casos de prueba con pedidos de 5 o más
  veces lo habitual muestra un aviso con motivo, y el 100 % de los casos con pedidos habituales no
  muestra aviso.
- **SC-002**: En el 100 % de los casos probados, el resultado de firmas, rechazos y caminos de
  aprobación es idéntico con el detector activo, sin modelo y con el detector fallando.
- **SC-003**: En el conjunto de prueba etiquetado, la precisión del detector es de al menos el
  **80 %**: de cada 10 avisos, al menos 8 corresponden a pedidos realmente inusuales. La
  exhaustividad también se informa.
- **SC-004**: Abrir el detalle de una solicitud y enviarla siguen respondiendo en menos de 2
  segundos para el 95 % de las peticiones, con la carga de EQ-04 (20 usuarios).
- **SC-005**: Ningún dato de las solicitudes sale del servidor para la detección. Se verifica en
  la revisión del código y de las dependencias.
- **SC-006**: El reentrenamiento con el historial de prueba termina en menos de 1 minuto, y el
  modelo sigue disponible después de recrear los contenedores.
- **SC-007**: Todos los motivos que se muestran incluyen el promedio de referencia y el valor
  pedido, y una persona sin conocimientos técnicos los entiende sin explicación adicional. Se
  revisa sobre los casos de prueba.

## Assumptions

- **Qué se evalúa**: cada línea de la solicitud (unidad, ítem, cantidad y monto = cantidad × valor
  unitario). Una solicitud tiene aviso si al menos una de sus líneas lo tiene.
- **Cuándo se evalúa**: al enviar la solicitud (`BORRADOR → PENDIENTE_VB_UNIDAD`), que es cuando
  entra al conducto regular. Un borrador no se evalúa.
- **Solo hacia arriba**: solo se avisa de cantidades o montos mayores que lo habitual. Pedir menos
  no es riesgo para el almacén.
- **Umbrales de presentación**: los valores 3 veces (FR-004), 5 pedidos previos (FR-006) y 200
  líneas (FR-007) son configurables. Estos son sus valores iniciales.
- **Lo que no cambia**: el aviso no forma parte del contenido firmado ni del PDF de firma (ADR-004).
  Agregarlo cambiaría lo que se firma.
- **Ciclo de reentrenamiento**: el reentrenamiento es manual, con el comando. No hay
  reentrenamiento automático periódico en este incremento.
- **Despliegue**: 007 no se despliega en producción sin la confirmación de la autora. Las pruebas
  se ejecutan en local.
- **Uso del historial**: el historial ficticio de los seeds sirve para entrenar y para los
  promedios. Al reentrenar se suman las solicitudes reales aprobadas o despachadas (ver
  Clarifications).
