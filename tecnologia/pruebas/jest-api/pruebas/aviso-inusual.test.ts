// Detector de pedidos inusuales (007; HU16, RF15, ADR-014): el aviso en el detalle, desde fuera.
// El contenedor api entrena el modelo al arrancar con el historial ficticio de los seeds.
import { API, cabeceras, firmar, http, registrarYEnviar } from '../apoyo/api';

const URL = `${API}/requerimientos`;

async function detalle(id: string, usuario: string) {
  const respuesta = await http().get(`${URL}/${id}`).set(await cabeceras(usuario));
  expect(respuesta.status).toBe(200);
  return respuesta.body;
}

describe('aviso de pedido inusual (HU16, RF15)', () => {
  test('el comandante ve el aviso con el motivo; el oficial que pide no', async () => {
    // BIM-11 pide unas 40 raciones (INT-001) por pedido en el historial.
    const id = await registrarYEnviar([['INT-001', 400]]);
    const aviso = (await detalle(id, 'cmdte.bim11')).aviso_inusual;
    expect(aviso).not.toBeNull();
    expect(aviso.items[0].codigo).toBe('INT-001');
    expect(aviso.items[0].motivo).toMatch(/^Pide [\d,]+ veces más que el promedio de su unidad/);
    expect((await detalle(id, 'oficial.bim11')).aviso_inusual).toBeNull();
  });

  test('un pedido habitual no tiene aviso', async () => {
    const id = await registrarYEnviar([['INT-001', 40]]);
    expect((await detalle(id, 'cmdte.bim11')).aviso_inusual).toBeNull();
  });

  test('solo informa: con aviso se puede firmar igual (FR-005)', async () => {
    const id = await registrarYEnviar([['INT-001', 400]]);
    const vista = await detalle(id, 'cmdte.bim11');
    expect(vista.acciones_disponibles).toEqual(expect.arrayContaining(['FIRMAR', 'RECHAZAR']));
    const respuesta = await firmar(id, 'cmdte.bim11');
    expect(respuesta.status).toBe(201);
    expect(respuesta.body.estado).toBe('PENDIENTE_CONFORMIDAD');
  });
});
