// Reglas de aprobación (RF04, ADR-008): autorización del COLOGE (HU04, RN03) y aprobación
// automática de bajo riesgo (HU06, RN04). Incremento 005.
import { API, cabeceras, despachar, firmar, http, registrarYEnviar } from '../apoyo/api';

const URL = `${API}/requerimientos`;

async function firmarEnOrden(id: string, pasos: [string, string][]) {
  for (const [usuario, siguiente] of pasos) {
    const respuesta = await firmar(id, usuario);
    expect(respuesta.status).toBe(201);
    expect(respuesta.body.estado).toBe(siguiente);
  }
}

async function nivelesFirmados(id: string): Promise<string[]> {
  const firmas = await http().get(`${URL}/${id}/firmas`).set(await cabeceras('auditor'));
  return firmas.body.map((f: { nivel: string }) => f.nivel);
}

async function historial(id: string) {
  const respuesta = await http().get(`${URL}/${id}/historial`).set(await cabeceras('auditor'));
  return respuesta.body as { accion: string; motivo: string | null; estado_nuevo: string }[];
}

const HASTA_COLOGE: [string, string][] = [
  ['cmdte.bim11', 'PENDIENTE_CONFORMIDAD'],
  ['jlog.1de', 'PENDIENTE_AUTORIZACION_COLOGE'],
];

describe('autorización del COLOGE (HU04, RN03)', () => {
  test('el material de guerra se envía sin bloqueo, lo firma el COLOGE y sigue al almacén', async () => {
    const id = await registrarYEnviar([['MG-001', 1]]);
    await firmarEnOrden(id, [
      ...HASTA_COLOGE,
      ['jlog.cologe', 'PENDIENTE_APROBACION'],
      ['jalm.smge', 'APROBADA'],
    ]);
    expect(await nivelesFirmados(id)).toEqual([
      'VB_UNIDAD',
      'CONFORMIDAD_GU',
      'AUTORIZACION_COLOGE',
      'APROBACION_ALMACEN',
    ]);
    const documento = await http().get(`${URL}/${id}/documento`).set(await cabeceras('jlog.cologe'));
    expect(documento.body.sellos[2].organo.codigo).toBe('COLOGE');
    expect((await despachar(id, [['MG-001', 1]], 'almacenero.smge')).status).toBe(201);
  });

  test('el COLOGE rechaza solo con motivo', async () => {
    const id = await registrarYEnviar([['MG-001', 1]]);
    await firmarEnOrden(id, HASTA_COLOGE);
    const rechazar = async (motivo?: string) =>
      http()
        .post(`${URL}/${id}/firmas`)
        .set(await cabeceras('jlog.cologe'))
        .send({ decision: 'RECHAZAR', documento_revisado: true, motivo });
    expect((await rechazar()).status).toBe(422);
    const respuesta = await rechazar('Fuera de la dotación asignada');
    expect(respuesta.status).toBe(201);
    expect(respuesta.body.estado).toBe('RECHAZADA');
  });

  test('404: el COLOGE no ve lo que no llegó a su nivel', async () => {
    const id = await registrarYEnviar([['MG-001', 1]]);
    expect((await http().get(`${URL}/${id}`).set(await cabeceras('jlog.cologe'))).status).toBe(404);
    expect((await firmar(id, 'jlog.cologe')).status).toBe(404);
  });
});

describe('aprobación automática de bajo riesgo (HU06, RN04)', () => {
  test('intendencia de monto bajo: APROBADA con la conformidad y sin firma del almacén', async () => {
    const id = await registrarYEnviar([['INT-001', 1]]);
    await firmarEnOrden(id, [
      ['cmdte.bim11', 'PENDIENTE_CONFORMIDAD'],
      ['jlog.1de', 'APROBADA'],
    ]);
    expect(await nivelesFirmados(id)).toEqual(['VB_UNIDAD', 'CONFORMIDAD_GU']);
    const ultima = (await historial(id)).pop()!;
    expect(ultima.accion).toBe('APROBACION_AUTOMATICA');
    expect(ultima.motivo).toContain('RN04');
    expect(ultima.motivo).toContain('Sin firma de persona');
  });
});
