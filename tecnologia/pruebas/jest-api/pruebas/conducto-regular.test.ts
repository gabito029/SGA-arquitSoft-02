// Conducto regular (RN01, RN02; ADR-007): orden de las firmas, ningún nivel firma dos veces,
// aislamiento por órgano (EQ-01) y revisión obligatoria del documento (002, FR-007).
import { API, cabeceras, firmar, http, registrarYEnviar } from '../apoyo/api';

const URL = `${API}/requerimientos`;

async function estado(id: string): Promise<string> {
  const respuesta = await http().get(`${URL}/${id}`).set(await cabeceras('oficial.bim11'));
  return respuesta.body.estado;
}

describe('conducto regular', () => {
  test('el orden es comandante → División → almacén, y cada firma avanza un estado', async () => {
    // S/ 660.00: sobre el umbral de la aprobación automática (RN04), firma el jefe de almacén.
    const id = await registrarYEnviar([['INT-003', 3]]);
    const pasos: [string, string][] = [
      ['cmdte.bim11', 'PENDIENTE_CONFORMIDAD'],
      ['jlog.1de', 'PENDIENTE_APROBACION'],
      ['jalm.sinte', 'APROBADA'],
    ];
    for (const [usuario, siguiente] of pasos) {
      const respuesta = await firmar(id, usuario);
      expect(respuesta.status).toBe(201);
      expect(await estado(id)).toBe(siguiente);
    }
    const firmas = await http().get(`${URL}/${id}/firmas`).set(await cabeceras('auditor'));
    expect(firmas.body.map((f: { nivel: string }) => f.nivel)).toEqual([
      'VB_UNIDAD',
      'CONFORMIDAD_GU',
      'APROBACION_ALMACEN',
    ]);
  });

  test('409 si la División firma antes del visto bueno del comandante', async () => {
    const id = await registrarYEnviar([['INT-003', 1]]);
    const respuesta = await firmar(id, 'jlog.1de');
    expect(respuesta.status).toBe(409);
    expect(await estado(id)).toBe('PENDIENTE_VB_UNIDAD');
  });

  test('409 NIVEL_YA_FIRMADO al firmar dos veces el mismo nivel', async () => {
    const id = await registrarYEnviar([['INT-003', 1]]);
    expect((await firmar(id, 'cmdte.bim11')).status).toBe(201);
    const segunda = await firmar(id, 'cmdte.bim11');
    expect(segunda.status).toBe(409);
    expect(segunda.body.codigo).toBe('NIVEL_YA_FIRMADO');
  });

  test('404 desde otra División: ni la ve ni la firma', async () => {
    const id = await registrarYEnviar([['INT-003', 1]]);
    expect((await firmar(id, 'cmdte.bim11')).status).toBe(201);
    const ajena = await cabeceras('jlog.2de');
    expect((await http().get(`${URL}/${id}`).set(ajena)).status).toBe(404);
    expect((await firmar(id, 'jlog.2de')).status).toBe(404);
  });

  test.each<[string, false | 'omitir']>([
    ['sin documento_revisado', 'omitir'],
    ['con documento_revisado = false', false],
  ])('422 al firmar %s, y el estado no cambia', async (_caso, revisado) => {
    const id = await registrarYEnviar([['INT-003', 1]]);
    const respuesta = await firmar(id, 'cmdte.bim11', revisado);
    expect(respuesta.status).toBe(422);
    expect(await estado(id)).toBe('PENDIENTE_VB_UNIDAD');
  });
});
