# Feature Specification: Despliegue del SGA en producción

**Feature Branch**: `004-despliegue`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Desplegar el SGA en producción respetando RC08 (Docker Compose),
ADR-010 (PDF en el disco del servidor), ADR-012 (Nginx con varias instancias de la API), ADR-013
(reinicio automático y healthcheck) y DA07 (bajo costo): un servidor EC2 en AWS (us-east-2) con
Docker Compose, publicado en sga.bluescreen404.me detrás de Cloudflare (DNS, CDN y HTTPS en modo
Full strict con un certificado de origen de Cloudflare), con CD desde GitHub Actions por SSH en
cada push a main, monitoreo de disponibilidad (EQ-06) con Uptime Kuma y pruebas de carga k6 contra
el sistema desplegado."

## Fuente de verdad y conflictos con el pedido

Según la constitución (principio I), `docs/` prevalece sobre el pedido; los conflictos se reportan
aquí y no se resuelven en silencio. Este incremento **no agrega reglas de negocio ni pantallas**:
pone en producción el sistema de 001 a 003 con el mismo Docker Compose (RC08), valida en el
entorno real **EQ-06** (disponibilidad, que hasta ahora estaba pendiente) y repite **EQ-04, EQ-09**
y el estrés de 2 000 VU contra el sistema desplegado.

| # | Pedido original | Lo que fija `docs/` | Cómo queda en esta especificación |
|---|---|---|---|
| C1 | Servidor de pago en la nube (máquina virtual, IP fija, disco) | DA07: "desarrollarse y ejecutarse sin herramientas de pago"; RC07 bajo costo | DA07 se refiere a las **herramientas** (todas siguen siendo de código abierto: Docker Compose, Nginx, PostgreSQL, Uptime Kuma, k6). El alojamiento es infraestructura, no una herramienta; se elige **un solo servidor** pequeño, sin servicios administrados, y se fija un **tope de gasto con alerta** (FR-016). Se registra como aclaración de alcance |
| C2 | Cloudflare delante del servidor (DNS, CDN, HTTPS) | El C4 nivel 2 no tiene CDN; Nginx es el punto de entrada (ADR-012); AC01 exige HTTPS | Cloudflare es un servicio **externo al sistema** (como el DNS): no es un contenedor nuevo ni cambia el C4. Nginx sigue siendo el balanceador y **termina HTTPS en el origen** con un certificado válido para Cloudflare (modo estricto), así el tráfico va cifrado de punta a punta (AC01, cierre de DT-02 ya hecho en 003) |
| C3 | Uptime Kuma | ADR-013 y C4 nivel 2: Uptime Kuma revisa `/health` y registra caídas; EQ-06 lo exige cada 20 s | Uptime Kuma se agrega como el contenedor de monitoreo que **ya prevé el C4** (no es una desviación). Su panel no se publica en Internet sin protección (FR-011) |
| C4 | k6 contra el sistema desplegado | EQ-04/EQ-09 con Locust (20 y 40 usuarios, p95 < 2 s) | Desviación ya aprobada (constitución v1.1.0): se usa k6 con el estímulo y las medidas de `docs/`. La red entre el generador de carga y el servidor se reporta junto con el resultado |
| C5 | CD "en cada push a main" | `docs/` no define CD; la constitución (VI) exige que un pipeline en rojo bloquee la integración | El despliegue ocurre en cada push a main **solo si el CI de ese commit termina en verde**; un commit en rojo no llega a producción |

## Clarifications

### Session 2026-11-30

Respondidas por el agente en modo autónomo con la opción más simple que respeta `docs/` y la
constitución (pedido de la autora).

- Q: ¿Cómo obtiene el servidor la versión nueva en cada despliegue: construyendo las imágenes en el
  servidor a partir del repositorio clonado, o recibiéndolas ya construidas desde el pipeline? →
  A: El servidor tiene el repositorio clonado en `/opt/sga` (rama main); el CD entra por SSH, se
  sitúa en el commit que pasó el CI y ejecuta `docker compose up -d --build` allí mismo. No se
  usa un registro de imágenes (DA07).
- Q: ¿Cómo se accede al panel de Uptime Kuma sin dejarlo abierto en Internet? → A: Uptime Kuma
  escucha solo en la interfaz local del servidor (127.0.0.1) y se abre por un túnel SSH; además
  tiene su propio usuario administrador. No se publica por Nginx ni por Cloudflare.
- Q: ¿Cuántas instancias de la API corren en producción? → A: 2 de forma permanente (ADR-012); la
  medición de EQ-09 con 1 instancia se hace bajando temporalmente a 1 y volviendo a 2.
- Q: ¿Qué datos tiene la base de producción? → A: Solo los seeds ficticios de demostración
  (RC13), con una contraseña de demo nueva y aleatoria que la autora guarda fuera del
  repositorio.
- Q: ¿Desde dónde se lanzan las pruebas de carga y qué cubren? → A: Desde la máquina de la autora,
  con los mismos scripts k6 de 003, contra `https://sga.bluescreen404.me` (a través de
  Cloudflare). Si Cloudflare limita o desafía la carga del estrés de 2 000 VU, se reporta como
  límite del entorno y no como falla del sistema.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Usar el SGA en producción por HTTPS (Priority: P1)

Un usuario de una unidad o de un almacén abre `https://sga.bluescreen404.me` desde su computadora
o su celular, inicia sesión y recorre el flujo principal (solicitud → firmas → despacho → acta
firmada y su PDF verificable), igual que en el entorno local. La conexión es siempre segura y los
PDF firmados se conservan en el servidor aunque el sistema se reinicie o se actualice.

**Why this priority**: sin el sistema en línea no hay despliegue que monitorear, actualizar ni
medir; es el entregable principal del incremento.

**Independent Test**: desde un navegador externo, abrir la dirección pública, comprobar el candado
de conexión segura, iniciar sesión con un usuario de demostración, emitir y verificar un PDF, y
comprobar que el estado de salud del sistema responde.

**Acceptance Scenarios**:

1. **Given** el sistema desplegado, **When** un usuario abre `http://sga.bluescreen404.me`,
   **Then** es redirigido a la versión `https://` y el navegador no muestra advertencias de
   certificado.
2. **Given** el sistema desplegado, **When** se consulta el estado de salud por la dirección
   pública, **Then** responde que el sistema está sano.
3. **Given** un acta firmada y su PDF emitido, **When** el sistema se reinicia o se despliega una
   versión nueva, **Then** el PDF sigue disponible y su verificación responde AUTENTICO.
4. **Given** el servidor, **When** alguien intenta conectarse a la aplicación directamente por la
   IP del servidor sin pasar por Cloudflare, **Then** la conexión es rechazada.
5. **Given** el sistema desplegado, **When** se revisa qué atiende las peticiones de la API,
   **Then** hay dos instancias de la API detrás del balanceador.

---

### User Story 2 - Actualización automática al integrar en main (Priority: P2)

La desarrolladora integra un cambio en la rama principal. Si las pruebas automáticas pasan, el
sistema en producción se actualiza solo, sin entrar al servidor; si la versión nueva no responde,
el sistema vuelve a la versión anterior y el pipeline lo informa en rojo.

**Why this priority**: evita despliegues manuales propensos a error y garantiza que solo llega a
producción código que pasó el CI (constitución, VI).

**Independent Test**: hacer un push a main con un cambio visible y verificar que en minutos la
dirección pública lo muestra; hacer un push con una versión que no arranca y verificar que la
anterior sigue en línea.

**Acceptance Scenarios**:

1. **Given** un push a main cuyo CI termina en verde, **When** el despliegue continuo corre,
   **Then** el servidor ejecuta el nuevo commit y el estado de salud responde en menos de 60 s.
2. **Given** un push a main cuyo CI termina en rojo, **When** termina el CI, **Then** no se
   despliega nada.
3. **Given** una versión nueva que no responde al estado de salud, **When** el despliegue la
   verifica, **Then** se restablece la versión anterior y el pipeline termina en rojo.
4. **Given** el pipeline, **When** se revisan sus registros, **Then** ningún secreto aparece
   impreso.

---

### User Story 3 - Disponibilidad monitoreada y recuperación automática (EQ-06) (Priority: P2)

La desarrolladora (o el docente) consulta el monitor de disponibilidad y ve el historial de
estado del sistema. Cuando la aplicación se cae, se reinicia sola y el monitor registra la caída y
la recuperación.

**Why this priority**: EQ-06 es el único escenario de calidad que exige el sistema desplegado con
monitoreo activo; sin él queda sin validar.

**Independent Test**: forzar la caída del contenedor de la API tres veces y comprobar en el monitor
que cada caída se registró y que el sistema volvió a responder en menos de 1 minuto.

**Acceptance Scenarios**:

1. **Given** el monitor activo, **When** revisa el estado de salud, **Then** lo hace cada 20
   segundos y guarda el historial.
2. **Given** el sistema en línea, **When** se fuerza la caída del contenedor de la API, **Then**
   se reinicia solo y vuelve a responder en menos de 1 minuto; se repite 3 veces.
3. **Given** el panel del monitor, **When** alguien sin credenciales intenta abrirlo desde
   Internet, **Then** no puede verlo ni modificarlo.

---

### User Story 4 - Rendimiento medido en producción (EQ-04, EQ-09 y estrés) (Priority: P3)

La desarrolladora ejecuta las pruebas de carga existentes contra la dirección pública y guarda los
resultados como evidencia del Sprint 2.

**Why this priority**: valida que el rendimiento medido en local se mantiene en el entorno real,
pero depende de que P1 esté terminado.

**Independent Test**: ejecutar las pruebas de carga de 20 usuarios (1 instancia), 40 usuarios (1 y
2 instancias) y el estrés progresivo, y comparar el p95 con el criterio de `docs/`.

**Acceptance Scenarios**:

1. **Given** el sistema desplegado, **When** se simulan 20 usuarios durante 5 minutos con la mezcla
   60/30/10 de EQ-04, **Then** se reporta el p95 y la tasa de errores por operación.
2. **Given** 40 usuarios simultáneos, **When** se mide con 1 y con 2 instancias, **Then** se
   comparan sus p95 frente al criterio de 2 s (EQ-09).
3. **Given** la carga progresiva hasta 2 000 usuarios virtuales, **When** termina, **Then** se
   reportan el p95, la tasa de errores y el punto de quiebre, sin dejar el servidor fuera de línea
   de forma permanente.

---

### Edge Cases

- El servidor se reinicia (mantenimiento o actualización del sistema operativo): todos los
  servicios vuelven solos y conservan sus datos (base de datos, PDF, historial del monitor).
- Dos pushes seguidos a main: los despliegues no se ejecutan en paralelo; el segundo espera.
- Falta el archivo de configuración con los secretos en el servidor: el despliegue falla con un
  mensaje claro y no deja el sistema a medias.
- El certificado de origen falta o no coincide con su clave: Nginx no debe arrancar con un
  certificado inválido en silencio; el despliegue lo detecta por el estado de salud.
- Cloudflare cambia sus rangos de IP: el procedimiento para actualizarlos queda documentado.
- La prueba de estrés satura el servidor: el reinicio automático lo recupera y el monitor lo
  registra; la prueba se ejecuta en un horario acordado.
- El gasto mensual se acerca al tope: llega una alerta antes de superarlo.

## Requirements *(mandatory)*

### Functional Requirements

**Publicación y seguridad**

- **FR-001**: El sistema DEBE estar publicado en `https://sga.bluescreen404.me`, y el dominio raíz
  `bluescreen404.me` DEBE quedar cubierto por el mismo certificado de origen.
- **FR-002**: Toda comunicación DEBE ser por HTTPS de extremo a extremo: del navegador a Cloudflare
  y de Cloudflare al servidor con un certificado que Cloudflare valida en modo estricto. Las
  peticiones HTTP DEBEN redirigir a HTTPS (AC01).
- **FR-003**: Los puertos web del servidor DEBEN aceptar conexiones solo desde los rangos de IP
  publicados por Cloudflare; el acceso administrativo DEBE ser solo con clave SSH (sin
  contraseñas).
- **FR-004**: La clave privada del certificado de origen DEBE generarse en el servidor y nunca salir
  de él; ningún secreto (contraseñas, secreto JWT, clave de firma, claves SSH) PUEDE versionarse ni
  imprimirse en los registros (principio X).
- **FR-005**: Los secretos de producción DEBEN ser nuevos y aleatorios, distintos de los del
  entorno local y de los ejemplos del repositorio.

**Ejecución (RC08, ADR-010, ADR-012, ADR-013)**

- **FR-006**: El sistema completo DEBE ejecutarse en el servidor con Docker Compose (RC08).
- **FR-007**: Nginx DEBE repartir las peticiones entre **2 instancias** de la API de forma
  permanente (ADR-012); solo durante la medición de EQ-09 con 1 instancia se baja a 1 y luego se
  vuelve a 2.
- **FR-008**: Cada contenedor DEBE reiniciarse automáticamente ante una caída y la API DEBE tener
  un chequeo de salud sobre `/health` (ADR-013); todos los servicios DEBEN volver solos tras un
  reinicio del servidor.
- **FR-009**: Los PDF firmados DEBEN guardarse en el disco del servidor (ADR-010) y, junto con la
  base de datos, persistir entre reinicios y despliegues.

**Monitoreo (EQ-06)**

- **FR-010**: Uptime Kuma DEBE revisar el estado de salud de la API cada 20 segundos y registrar
  caídas y recuperaciones.
- **FR-011**: El panel de Uptime Kuma NO PUEDE quedar expuesto a Internet: escucha solo en la
  interfaz local del servidor, se abre por un túnel SSH y exige su propio usuario administrador.
- **FR-012**: La prueba de recuperación de EQ-06 (caída forzada del contenedor de la API, 3
  repeticiones, recuperación < 1 min) DEBE ejecutarse en el servidor y guardar su evidencia.

**Despliegue continuo**

- **FR-013**: Cada push a main cuyo CI termine en verde DEBE desplegar ese commit en el servidor por
  SSH, sin intervención manual: el servidor actualiza su copia del repositorio a ese commit y
  reconstruye y levanta los servicios con Docker Compose. Un CI en rojo NO PUEDE desplegar.
- **FR-014**: El despliegue DEBE verificar el estado de salud tras actualizar y, si no responde,
  restablecer la versión anterior y terminar en rojo.
- **FR-015**: El despliegue DEBE usar un usuario del servidor dedicado, distinto del administrador,
  y los nombres de los secretos que necesita DEBEN estar documentados.

**Costo y operación**

- **FR-016**: DEBE existir una alerta de presupuesto mensual de 40 USD que avise por correo a la
  autora.
- **FR-017**: El servidor DEBE aplicar automáticamente las actualizaciones de seguridad del
  sistema operativo.

**Rendimiento y evidencias**

- **FR-018**: Las pruebas de carga existentes (EQ-04, EQ-09 y estrés de 2 000 VU) DEBEN poder
  ejecutarse contra la dirección pública y sus resultados DEBEN guardarse en `evidencias/`.
- **FR-019**: El README DEBE indicar la URL de producción y cómo se despliega y monitorea el
  sistema, sin incluir secretos.

**Ajuste de la bandeja tras las pruebas en producción (pedido de la autora, 2026-12-02)**

- **FR-020**: El resumen de la bandeja (T110 de 001) DEBE mostrar los totales por estado de **todas**
  las solicitudes visibles para el usuario (data-model.md §7 de 001), no solo los de la página
  cargada. No cambian con el filtro ni con la página, y no requieren otra llamada a la API: la
  respuesta de la bandeja agrega `totales_por_estado`. Es la única pantalla que cambia en 004.

### Key Entities

- **Servidor de producción**: la máquina donde corre Docker Compose; tiene una IP pública fija, un
  disco persistente y un usuario administrador y otro de despliegue.
- **Configuración de producción**: el archivo de variables de entorno del servidor con los
  secretos; nunca se versiona.
- **Certificado de origen**: el certificado que Cloudflare emite para el servidor y su clave
  privada, que solo existe en el servidor.
- **Monitor de disponibilidad**: el historial de estado de `/health` (latidos, caídas,
  recuperaciones).
- **Secretos del CD**: los valores que el pipeline usa para conectarse al servidor.
- **Evidencias**: reportes de EQ-06, EQ-04, EQ-09 y estrés tomados en producción.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La dirección pública responde por HTTPS sin advertencias en navegadores de
  escritorio y celular, y el 100 % de las peticiones HTTP se redirigen a HTTPS.
- **SC-002**: Una conexión a los puertos web del servidor que no venga de Cloudflare falla en el
  100 % de los intentos.
- **SC-003**: Un cambio integrado en main con el CI en verde está en producción en menos de 15
  minutos sin pasos manuales.
- **SC-004**: En las 3 repeticiones de EQ-06 la aplicación vuelve a responder en menos de 1 minuto,
  y el monitor registra las 3 caídas y recuperaciones.
- **SC-005**: Con 20 usuarios simultáneos (EQ-04) y con 40 usuarios en 2 instancias (EQ-09), el
  95 % de las operaciones responde en menos de 2 segundos medido contra la dirección pública; si
  no se cumple, se reporta la causa con datos.
- **SC-006**: Tras reiniciar el servidor, el sistema vuelve a estar disponible en menos de 5
  minutos sin intervención, con sus datos y PDF intactos.
- **SC-007**: Antes de crear cualquier recurso con costo, la autora conoce el gasto mensual
  previsto y lo aprueba; la alerta de presupuesto avisa por correo al llegar al 50 %, 80 % y 100 %
  del tope de 40 USD (gasto real, sin descontar créditos).
- **SC-008**: Ningún secreto aparece en el repositorio ni en los registros del pipeline.

## Assumptions

- La autora administra la zona DNS `bluescreen404.me` en Cloudflare y crea allí el registro DNS
  (con proxy) y el certificado de origen a partir de la solicitud de firma generada en el servidor.
- El proveedor de nube, la región (us-east-2) y el tamaño del servidor (2 vCPU, 4 GB, 30 GB) los
  fija la autora; el tamaño alcanza para 2 instancias de la API, PostgreSQL, Redis, Nginx y Uptime
  Kuma.
- Se reutilizan el CI, el workflow de CD, las imágenes, Nginx con HTTPS y las pruebas k6, Postman,
  Playwright y Lighthouse de 003; este incremento los adapta al servidor real.
- Los datos de producción son los seeds ficticios de demostración (RC13); no hay datos reales.
- Cloudflare se usa en su plan gratuito; su CDN cachea solo los archivos estáticos del frontend
  con huella, nunca las respuestas de la API.
- Las pruebas de carga se lanzan desde la máquina de la autora contra la dirección pública; la
  latencia de red hasta el servidor forma parte de la medida y se reporta. Un límite de Cloudflare
  durante el estrés de 2 000 VU se reporta como límite del entorno.
- Al terminar el curso, la autora decide si conserva o elimina los recursos de la nube.
