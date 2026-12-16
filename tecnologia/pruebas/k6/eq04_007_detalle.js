// EQ-04 para 007 (SC-004, análisis E1): con el detector de pedidos inusuales activo, el detalle de
// una solicitud con aviso y el envío (donde corre el detector) siguen con p95 < 2 s y < 1 % de
// errores, con 20 usuarios concurrentes durante 5 minutos. Solo en local: 007 no está desplegado.
//   k6 run -e CONTRASENA=... --summary-export ../../evidencias/EQ-04/007-detalle/k6-resumen.json k6/eq04_007_detalle.js
import http from 'k6/http';
import { check, fail, sleep } from 'k6';
import { BASE_URL, iniciarSesion } from './comun.js';

const API = `${BASE_URL}/api/v1`;

export const options = {
  scenarios: {
    eq04: { executor: 'constant-vus', vus: 20, duration: '5m' },
  },
  thresholds: {
    http_req_duration: ['p(95)<2000'],
    http_req_failed: ['rate<0.01'],
    'http_req_duration{nombre:detalle}': ['p(95)<2000'],
    'http_req_duration{nombre:envio}': ['p(95)<2000'],
  },
};

function cabeceras(token) {
  return { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };
}

function registrar(oficial, itemId, cantidad, etiquetas = {}) {
  const r = http.post(
    `${API}/requerimientos`,
    JSON.stringify({ items: [{ item_id: itemId, cantidad }] }),
    { headers: oficial, responseType: 'text', tags: { nombre: 'registro', ...etiquetas } },
  );
  check(r, { 'registro 201': (x) => x.status === 201 });
  return r.status === 201 ? r.json('id') : null;
}

function enviar(oficial, id) {
  const r = http.post(`${API}/requerimientos/${id}/enviar`, null, {
    headers: oficial,
    tags: { nombre: 'envio' },
  });
  check(r, { 'envio 200': (x) => x.status === 200 });
}

/** Una solicitud inusual enviada (400 raciones; lo habitual de la BIM-11 son unas 40). */
export function setup() {
  const oficial = cabeceras(iniciarSesion('oficial.bim11'));
  const comandante = cabeceras(iniciarSesion('cmdte.bim11'));
  const racion = http
    .get(`${API}/catalogo/items?categoria=INTENDENCIA`, { headers: oficial, responseType: 'text' })
    .json()
    .find((i) => i.codigo === 'INT-001');
  if (!racion) fail('No está el ítem INT-001 en el catálogo.');
  const id = registrar(oficial, racion.id, 400);
  enviar(oficial, id);
  const vista = http.get(`${API}/requerimientos/${id}`, { headers: comandante, responseType: 'text' });
  if (!vista.json('aviso_inusual')) fail('La solicitud de prueba no tiene aviso: ¿se entrenó el modelo?');
  return { oficial, comandante, itemId: racion.id, inusualId: id };
}

/** 50 % detalle con aviso (comandante) y 50 % registro + envío (oficial), con cantidades variadas. */
export default function (datos) {
  if (Math.random() < 0.5) {
    const r = http.get(`${API}/requerimientos/${datos.inusualId}`, {
      headers: datos.comandante,
      tags: { nombre: 'detalle' },
    });
    check(r, { 'detalle 200': (x) => x.status === 200 });
  } else {
    const cantidad = Math.random() < 0.2 ? 400 : 30 + Math.floor(Math.random() * 20);
    const id = registrar(datos.oficial, datos.itemId, cantidad);
    if (id) enviar(datos.oficial, id);
  }
  sleep(1);
}
