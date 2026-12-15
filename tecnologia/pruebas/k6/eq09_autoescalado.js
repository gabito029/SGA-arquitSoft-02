// EQ-09 del autoescalado (006, US4; research R17; SC-009).
//
// Modo "tramos" (por defecto): 2 min de calentamiento con 10 VU, subida a 60 VU sostenida hasta el
// minuto 6 y bajada a 2 VU durante 16 min. Cada petición lleva la etiqueta del tramo para sacar el
// p95 de cada uno; linea-de-tiempo.sh lo cruza con el log del autoescalador.
//
// Modo "constante" (SC-009): la misma carga fija con el autoescalador apagado, una vez con 2
// réplicas y otra con 4, para comparar el p95 bajo la misma carga:
//   docker compose ... up -d --scale api=2 && k6 run -e MODO=constante -e ETIQUETA=2-replicas ...
//   docker compose ... up -d --scale api=4 && k6 run -e MODO=constante -e ETIQUETA=4-replicas ...
//
// Solo en local (regla de la autora); contra producción, únicamente con su confirmación.
//
// CARGA=lectura (la que se usa en producción): solo bandeja (50 %), detalle de una solicitud que
// ya existe (25 %) y panel del almacenero (25 %). No registra nada, ni en el setup.
// PRUEBA_CORTA=1 reduce los tramos a 20 s con 5 VU, para comprobar el script antes de una corrida.
//
// Los tramos se pueden ajustar sin cambiar el script (los valores por defecto son los de arriba):
//   VUS_SUBIDA (60), SUBIDA_SEG (240: duración del tramo de subida, con 30 s de rampa),
//   VUS_BAJADA (2), BAJADA_SEG (960: duración del tramo de bajada, con 30 s de rampa).
// linea-de-tiempo.sh pasa los mismos valores al procesar, para que los tramos coincidan.
import http from 'k6/http';
import { check, sleep } from 'k6';
import exec from 'k6/execution';
import { BASE_URL, iniciarSesion, mezcla, preparar } from './comun.js';

const CARGA = __ENV.CARGA || 'mixta';
const API = `${BASE_URL}/api/v1`;

const MODO = __ENV.MODO || 'tramos';
const ETIQUETA = __ENV.ETIQUETA || MODO;

// Fin de cada tramo en segundos desde el inicio (modo tramos).
const VUS_SUBIDA = Number(__ENV.VUS_SUBIDA || 60);
const SUBIDA_SEG = Number(__ENV.SUBIDA_SEG || 240);
const VUS_BAJADA = Number(__ENV.VUS_BAJADA ?? 2);
const BAJADA_SEG = Number(__ENV.BAJADA_SEG || 960);
const TRAMOS = [
  ['calentamiento', 120],
  ['subida', 120 + SUBIDA_SEG],
  ['bajada', 120 + SUBIDA_SEG + BAJADA_SEG],
];

const ESCENARIOS = {
  tramos: {
    executor: 'ramping-vus',
    startVUs: 10,
    stages: __ENV.PRUEBA_CORTA ? [{ duration: '20s', target: 5 }] : [
      { duration: '2m', target: 10 },
      { duration: '30s', target: VUS_SUBIDA },
      { duration: `${SUBIDA_SEG - 30}s`, target: VUS_SUBIDA },
      { duration: '30s', target: VUS_BAJADA },
      { duration: `${BAJADA_SEG - 30}s`, target: VUS_BAJADA },
    ],
  },
  constante: {
    executor: 'constant-vus',
    vus: Number(__ENV.VUS || 40),
    duration: __ENV.DURACION || '5m',
  },
};

export const options = {
  scenarios: { eq09: ESCENARIOS[MODO] },
  tags: { corrida: ETIQUETA },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    // Submétricas por tramo: el resumen de k6 muestra el p95 de cada uno.
    'http_req_duration{tramo:calentamiento}': ['p(95)<2000'],
    'http_req_duration{tramo:subida}': ['p(95)<5000'],
    'http_req_duration{tramo:bajada}': ['p(95)<2000'],
    'http_req_duration{tramo:constante}': ['p(95)<5000'],
  },
};

function prepararLectura() {
  const oficial = { Authorization: `Bearer ${iniciarSesion('oficial.bim11')}` };
  const almacenero = { Authorization: `Bearer ${iniciarSesion('almacenero.sinte')}` };
  const bandeja = http.get(`${API}/requerimientos?page=1&size=20`, {
    headers: oficial,
    responseType: 'text',
  });
  const items = bandeja.status === 200 ? bandeja.json('items') : [];
  return { lectura: true, oficial, almacenero, requerimientoId: items.length ? items[0].id : null };
}

function lectura(datos, etiquetas) {
  const azar = Math.random();
  let r;
  if (azar < 0.25) {
    r = http.get(`${API}/reportes/panel-almacen`, {
      headers: datos.almacenero,
      tags: { nombre: 'panel', ...etiquetas },
    });
    check(r, { 'panel 200': (x) => x.status === 200 });
  } else if (azar < 0.5 && datos.requerimientoId) {
    r = http.get(`${API}/requerimientos/${datos.requerimientoId}`, {
      headers: datos.oficial,
      tags: { nombre: 'detalle', ...etiquetas },
    });
    check(r, { 'detalle 200': (x) => x.status === 200 });
  } else {
    r = http.get(`${API}/requerimientos?page=1&size=20`, {
      headers: datos.oficial,
      tags: { nombre: 'bandeja', ...etiquetas },
    });
    check(r, { 'bandeja 200': (x) => x.status === 200 });
  }
}

export function setup() {
  return CARGA === 'lectura' ? prepararLectura() : preparar();
}

function tramoActual() {
  if (MODO !== 'tramos') return 'constante';
  const segundos = (Date.now() - exec.scenario.startTime) / 1000;
  const tramo = TRAMOS.find(([, fin]) => segundos < fin);
  return tramo ? tramo[0] : 'bajada';
}

export default function (datos) {
  const etiquetas = { tramo: tramoActual() };
  if (datos.lectura) lectura(datos, etiquetas);
  else mezcla(datos, etiquetas);
  sleep(1);
}
