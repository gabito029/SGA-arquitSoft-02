# Feature Specification: Autorización del COLOGE y aprobación automática

**Feature Branch**: `005-cologe-aprobacion`

**Created**: 2026-12-02

**Status**: Draft

**Input**: User description: "Implementa el incremento 005: HU04 (autorización del COLOGE), HU06
(aprobación automática de bajo riesgo), RF04, RC09 y ADR-008. Un requerimiento de material de guerra
o de monto mayor a UMBRAL_MONTO_ALTO, tras la conformidad de la Gran Unidad, pasa a un nuevo estado
PENDIENTE_COLOGE; el jefe de logística del COLOGE (jlog.cologe) revisa el documento y firma, o
rechaza con motivo, con el mismo mecanismo y el mismo sello; luego sigue al almacén. Se elimina el
bloqueo 409 REQUIERE_COLOGE. Un requerimiento de intendencia y monto menor o igual a
UMBRAL_APROBACION_AUTOMATICA se aprueba automáticamente en el almacén tras la conformidad, registrado
en el historial y la auditoría como aprobación por regla, sin firma de persona."

## Fuente de verdad y conflictos con el pedido

Según la constitución (principio I), `docs/` prevalece; los conflictos se reportan aquí. Este
incremento cierra las dos desviaciones temporales del MVP: el bloqueo de RN03 y la posposición de
RN04.

| # | Pedido original | Lo que fija `docs/` | Cómo queda en esta especificación |
|---|---|---|---|
| C1 | Nuevo estado `PENDIENTE_COLOGE` | El diagrama de estados lo llama `PENDIENTE_AUTORIZACION_COLOGE` (diseño interno, §5); ya existe desde 001 sin alcanzarse | Se usa el nombre de `docs/`. Su etiqueta es "En autorización del COLOGE" |
| C2 | Monto **mayor** a `UMBRAL_MONTO_ALTO` | EQ-07: el monto **a partir del cual** se necesita al COLOGE | Se conserva "mayor **o igual**", como en 001: en el umbral exacto interviene el COLOGE |
| C3 | Rol nuevo del COLOGE | Actor "Jefe de Logística del COLOGE" | Rol `JEFE_LOGISTICA_COLOGE`, del órgano COLOGE |
| C4 | Aprobación automática "en el almacén" | Transición `PENDIENTE_CONFORMIDAD → APROBADA` con la conformidad | La solicitud pasa directo a APROBADA; no espera la firma del jefe de almacén |
| C5 | `UMBRAL_APROBACION_AUTOMATICA` | RN04 no fija el monto; ADR-008: las reglas van en la configuración | Valor configurable, S/ 500.00 por defecto |

## Clarifications

### Session 2026-12-02

Respondidas por el agente en modo autónomo con la opción más simple fiel a `docs/` (pedido de la
autora).

- Q: ¿Cuándo se evalúan las reglas? → A: Al dar la conformidad, con el monto total fijado al enviar y
  la configuración vigente en ese momento.
- Q: Si una solicitud cumple la regla del COLOGE y la automática, ¿cuál manda? → A: La del COLOGE:
  ningún nivel se omite (RN02).
- Q: ¿Qué solicitudes ve el jefe de logística del COLOGE? → A: Las que llegaron a su nivel, en
  cualquier estado posterior, de todas las Grandes Unidades (mínimo privilegio, EQ-01). Las demás
  responden 404.
- Q: El historial exige usuario y órgano (AC08) y el sistema no es un actor. ¿Qué se registra en la
  aprobación automática? → A: Una entrada propia con la regla, el monto y el umbral como motivo, y la
  persona cuya conformidad activó la regla. No se crea ninguna firma del nivel del almacén, y la
  interfaz dice que no hubo firma de persona.
- Q: ¿La aprobación automática agrega un sello al documento? → A: No. Los sellos son firmas de
  personas; el documento queda con los del comandante y la Gran Unidad.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Autorización del COLOGE (HU04) (Priority: P1)

El jefe de logística del COLOGE ve las solicitudes de material de guerra o de monto alto que ya
tienen la conformidad de la Gran Unidad, revisa el documento oficial y las autoriza con su firma
digital, o las rechaza con un motivo. Después siguen al jefe de almacén.

**Why this priority**: sin este nivel, el material de guerra no se puede tramitar (RN03, RC09).

**Independent Test**: registrar 1 casco balístico, recorrer todas las firmas hasta el acta y comprobar
los cuatro sellos del documento.

**Acceptance Scenarios**:

1. **Given** un borrador de material de guerra, **When** el oficial lo envía, **Then** pasa al visto
   bueno de la unidad, sin bloqueo.
2. **Given** una solicitud de material de guerra en conformidad, **When** firma la Gran Unidad,
   **Then** queda "En autorización del COLOGE".
3. **Given** una solicitud de intendencia con monto igual o mayor al umbral alto, **When** firma la
   Gran Unidad, **Then** queda "En autorización del COLOGE".
4. **Given** una solicitud en autorización, **When** el jefe del COLOGE revisa el documento y firma,
   **Then** pasa a la aprobación del almacén y el documento y su PDF muestran el sello del COLOGE.
5. **Given** una solicitud en autorización, **When** el jefe del COLOGE rechaza sin motivo, **Then**
   se le pide; con motivo, queda Rechazada.
6. **Given** una solicitud en autorización, **When** intenta firmar el jefe de almacén u otro nivel,
   **Then** se rechaza y el estado no cambia.

---

### User Story 2 - Aprobación automática de bajo riesgo (HU06) (Priority: P2)

El oficial de logística registra una solicitud pequeña de intendencia. Tras el visto bueno y la
conformidad queda Aprobada, lista para despachar, sin esperar la firma del jefe de almacén.

**Why this priority**: ahorra una firma innecesaria, pero el flujo funciona sin ella.

**Independent Test**: registrar 1 ración, firmar los dos primeros niveles y comprobar que queda
Aprobada, que no hay firma del almacén y que el historial explica la regla.

**Acceptance Scenarios**:

1. **Given** una solicitud de intendencia con monto menor o igual al umbral automático, **When** firma
   la Gran Unidad, **Then** queda Aprobada y el almacenero puede despacharla.
2. **Given** esa solicitud, **When** se consulta la línea de tiempo, **Then** hay una entrada
   "Aprobación automática por regla" con la regla, el monto y el umbral, y sin firma de persona.
3. **Given** una solicitud de intendencia con monto mayor al umbral automático y menor al alto,
   **When** firma la Gran Unidad, **Then** espera la aprobación del jefe de almacén, como antes.
4. **Given** una solicitud de material de guerra de monto muy bajo, **When** firma la Gran Unidad,
   **Then** va al COLOGE: nunca se aprueba automáticamente.

---

### User Story 3 - Reglas en la configuración (RF04, ADR-008) (Priority: P3)

Los dos montos que deciden el camino se cambian en la configuración, sin tocar el código.

**Why this priority**: EQ-07 mide que cambiar la regla no afecte a otros módulos.

**Independent Test**: cambiar cada umbral y comprobar que cambia el camino de la misma solicitud.

**Acceptance Scenarios**:

1. **Given** un umbral automático distinto, **When** se da la conformidad de la misma solicitud,
   **Then** cambia el camino.
2. **Given** una configuración sin el umbral automático, **When** arranca el sistema, **Then** usa el
   valor por defecto y funciona.

### Edge Cases

- Monto exactamente igual al umbral automático: se aprueba automáticamente.
- Monto exactamente igual al umbral alto: va al COLOGE.
- Umbral automático mayor que el alto: manda la regla del COLOGE.
- Rechazo en la conformidad: no se evalúa ninguna regla; queda Rechazada.
- Otra persona cambia la solicitud a la vez: conserva el 409 ESTADO_CAMBIADO.
- Entradas antiguas "Envío bloqueado": se conservan y se siguen mostrando.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El envío NO DEBE bloquearse por la regla del COLOGE; el 409 REQUIERE_COLOGE desaparece
  (reemplaza a FR-012 de 001).
- **FR-002**: Al dar la conformidad, el sistema DEBE decidir el camino con las reglas configuradas:
  COLOGE, almacén o aprobación automática (RF04).
- **FR-003**: El material de guerra o un monto mayor o igual al umbral alto DEBE pasar a
  PENDIENTE_AUTORIZACION_COLOGE (RN03).
- **FR-004**: Solo el rol JEFE_LOGISTICA_COLOGE PUEDE firmar o rechazar ese nivel, una sola vez, tras
  confirmar que revisó el documento; el rechazo exige motivo.
- **FR-005**: La autorización DEBE llevar a PENDIENTE_APROBACION, nunca directo a APROBADA.
- **FR-006**: La firma del COLOGE DEBE usar el mismo mecanismo que las demás y aparecer como sello en
  el documento y el PDF, con verificación de integridad.
- **FR-007**: El jefe de logística del COLOGE DEBE ver solo las solicitudes que llegaron a su nivel.
- **FR-008**: La intendencia con monto menor o igual al umbral automático DEBE pasar a APROBADA al dar
  la conformidad, salvo que requiera al COLOGE (RN04).
- **FR-009**: La aprobación automática DEBE registrarse en el historial y la auditoría, en la misma
  transacción, con la regla, el monto y el umbral, y sin crear una firma del nivel del almacén.
- **FR-010**: Los dos umbrales DEBEN leerse de la configuración, con valores por defecto.
- **FR-011**: La interfaz DEBE mostrar la insignia del estado, las acciones Firmar y Rechazar al jefe
  del COLOGE, el sello y la entrada automática en la línea de tiempo.
- **FR-012**: Los datos de prueba DEBEN incluir el usuario `jlog.cologe`, del órgano COLOGE.

### Key Entities

- **Regla de aprobación**: decide el camino según la categoría y el monto.
- **Firma**: agrega el nivel "Autorización del COLOGE".
- **Entrada del historial**: agrega la acción "Aprobación automática".
- **Usuario**: agrega el rol "Jefe de logística del COLOGE".

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de las solicitudes de material de guerra llega al almacén solo con la firma del
  COLOGE.
- **SC-002**: Una solicitud de bajo riesgo queda lista para despachar con 2 firmas en lugar de 3.
- **SC-003**: El 100 % de las aprobaciones automáticas queda explicada en el historial y la auditoría,
  con 0 firmas del nivel del almacén.
- **SC-004**: El documento de una solicitud autorizada muestra 4 sellos y su PDF se verifica como
  AUTENTICO; con un byte cambiado, ALTERADO.
- **SC-005**: Cambiar un umbral cambia el camino sin modificar el código.

## Assumptions

- Hay un solo jefe de logística del COLOGE en los datos de prueba.
- Los montos están en soles.
- La base de producción se reinicia con los datos de prueba si el incremento se publica; no hay
  solicitudes reales que migrar.
- Fuera de alcance: pantalla para editar las reglas, alertas, roles de administrador.
