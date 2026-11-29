// Anulación (RN06): solo desde BORRADOR, con motivo; nada se borra.
import { API, cabeceras, http, registrar, registrarYEnviar } from '../apoyo/api';

const URL = `${API}/requerimientos`;
const MOTIVO = { motivo: 'Solicitud duplicada (prueba Jest)' };

describe('anulación', () => {
  test('200 desde BORRADOR con motivo: queda ANULADA y sigue consultable', async () => {
    const id = await registrar([['INT-005', 1]]);
    const auth = await cabeceras('oficial.bim11');
    const respuesta = await http().post(`${URL}/${id}/anular`).set(auth).send(MOTIVO);
    expect(respuesta.status).toBe(200);
    expect(respuesta.body.estado).toBe('ANULADA');
    expect((await http().get(`${URL}/${id}`).set(auth)).status).toBe(200);
  });

  test('422 sin motivo', async () => {
    const id = await registrar([['INT-005', 1]]);
    const respuesta = await http().post(`${URL}/${id}/anular`).set(await cabeceras('oficial.bim11')).send({});
    expect(respuesta.status).toBe(422);
  });

  test('409 una vez enviada: ya no puede anularse', async () => {
    const id = await registrarYEnviar([['INT-005', 1]]);
    const respuesta = await http().post(`${URL}/${id}/anular`).set(await cabeceras('oficial.bim11')).send(MOTIVO);
    expect(respuesta.status).toBe(409);
  });
});
