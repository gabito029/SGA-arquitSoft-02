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
import { sleep } from 'k6';
import exec from 'k6/execution';
import { mezcla, preparar } from './comun.js';

const MODO = __ENV.MODO || 'tramos';
const ETIQUETA = __ENV.ETIQUETA || MODO;

// Fin de cada tramo en segundos desde el inicio (modo tramos).
const TRAMOS = [
  ['calentamiento', 120],
  ['subida', 360],
  ['bajada', 1320],
];

const ESCENARIOS = {
  tramos: {
    executor: 'ramping-vus',
    startVUs: 10,
    stages: [
      { duration: '2m', target: 10 },
      { duration: '30s', target: 60 },
      { duration: '3m30s', target: 60 },
      { duration: '30s', target: 2 },
      { duration: '15m30s', target: 2 },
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

export function setup() {
  return preparar();
}

function tramoActual() {
  if (MODO !== 'tramos') return 'constante';
  const segundos = (Date.now() - exec.scenario.startTime) / 1000;
  const tramo = TRAMOS.find(([, fin]) => segundos < fin);
  return tramo ? tramo[0] : 'bajada';
}

export default function (datos) {
  mezcla(datos, { tramo: tramoActual() });
  sleep(1);
}
