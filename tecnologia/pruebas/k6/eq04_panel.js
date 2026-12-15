// EQ-04 del panel (006, research R9): 20 usuarios concurrentes durante 5 minutos, 50 % panel del
// almacenero (almacenero.sinte y almacenero.smge) y 50 % resumen de los firmantes.
// Umbral de docs/: p95 < 2 s y menos de 1 % de errores. Se corre dos veces para comparar la caché
// de los contadores del resumen (US6): con RESUMEN_CACHE_ACTIVA=true y con false en la API.
//   k6 run -e CONTRASENA=... -e ETIQUETA=con-cache \
//     --summary-export ../../evidencias/EQ-04/006-panel/k6-con-cache.json k6/eq04_panel.js
import http from 'k6/http';
import { check, sleep } from 'k6';
import { BASE_URL, iniciarSesion } from './comun.js';

const API = `${BASE_URL}/api/v1`;
const ALMACENEROS = ['almacenero.sinte', 'almacenero.smge'];
const FIRMANTES = ['oficial.bim11', 'cmdte.bim11', 'jlog.1de', 'jlog.cologe', 'jalm.sinte'];
const ETIQUETA = __ENV.ETIQUETA || 'sin-etiqueta';

export const options = {
  scenarios: {
    eq04_panel: { executor: 'constant-vus', vus: 20, duration: __ENV.DURACION || '5m' },
  },
  tags: { corrida: ETIQUETA },
  thresholds: {
    http_req_duration: ['p(95)<2000'],
    http_req_failed: ['rate<0.01'],
    'http_req_duration{nombre:panel}': ['p(95)<2000'],
    'http_req_duration{nombre:resumen}': ['p(95)<2000'],
  },
};

export function setup() {
  const tokens = {};
  for (const usuario of [...ALMACENEROS, ...FIRMANTES]) tokens[usuario] = iniciarSesion(usuario);
  return tokens;
}

function elegir(lista) {
  return lista[Math.floor(Math.random() * lista.length)];
}

export default function (tokens) {
  if (Math.random() < 0.5) {
    const usuario = elegir(ALMACENEROS);
    const r = http.get(`${API}/reportes/panel-almacen`, {
      headers: { Authorization: `Bearer ${tokens[usuario]}` },
      tags: { nombre: 'panel' },
    });
    check(r, { 'panel 200': (x) => x.status === 200 });
  } else {
    const usuario = elegir(FIRMANTES);
    const r = http.get(`${API}/reportes/resumen`, {
      headers: { Authorization: `Bearer ${tokens[usuario]}` },
      tags: { nombre: 'resumen' },
    });
    check(r, { 'resumen 200': (x) => x.status === 200 });
  }
  sleep(1);
}
