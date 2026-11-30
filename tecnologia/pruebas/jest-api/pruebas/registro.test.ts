// Registro y envío de una solicitud (HU02, RF02) y la regla RN03 del COLOGE.
import { API, cabeceras, cuerpo, enviar, http, itemId, registrar } from '../apoyo/api';

const URL = `${API}/requerimientos`;

describe('registro y envío', () => {
  test('201 al registrar: queda en BORRADOR; 200 al enviar: pasa al visto bueno', async () => {
    const auth = await cabeceras('oficial.bim11');
    const creada = await http().post(URL).set(auth).send(await cuerpo(['INT-002', 1]));
    expect(creada.status).toBe(201);
    expect(creada.body.estado).toBe('BORRADOR');
    expect(creada.body.unidad.codigo).toBe('BIM-11');

    const enviada = await enviar(creada.body.id);
    expect(enviada.status).toBe(200);
    expect(enviada.body.estado).toBe('PENDIENTE_VB_UNIDAD');
  });

  test.each([
    ['sin ítems', { items: [] }],
    ['sin el campo items', {}],
  ])('422 %s', async (_caso, datos) => {
    const respuesta = await http().post(URL).set(await cabeceras('oficial.bim11')).send(datos);
    expect(respuesta.status).toBe(422);
    expect(respuesta.body.codigo).toBe('VALIDACION');
  });

  test('422 con cantidad 0, indicando el campo', async () => {
    const respuesta = await http()
      .post(URL)
      .set(await cabeceras('oficial.bim11'))
      .send({ items: [{ item_id: await itemId('INT-001'), cantidad: 0 }] });
    expect(respuesta.status).toBe(422);
    expect(respuesta.body.detalles.map((d: { campo: string }) => d.campo)).toContain('items.0.cantidad');
  });

  test('422 con un ítem repetido', async () => {
    const id = await itemId('INT-001');
    const respuesta = await http()
      .post(URL)
      .set(await cabeceras('oficial.bim11'))
      .send({ items: [{ item_id: id, cantidad: 1 }, { item_id: id, cantidad: 2 }] });
    expect(respuesta.status).toBe(422);
  });

  test('403: un rol que no es el oficial de logística no registra', async () => {
    const respuesta = await http().post(URL).set(await cabeceras('cmdte.bim11')).send(await cuerpo(['INT-001', 1]));
    expect(respuesta.status).toBe(403);
  });
});

describe('regla RN03: autorización del COLOGE', () => {
  test('409 REQUIERE_COLOGE al enviar material de guerra; la solicitud sigue en BORRADOR', async () => {
    const id = await registrar([['MG-001', 1]]);
    const respuesta = await enviar(id);
    expect(respuesta.status).toBe(409);
    expect(respuesta.body.codigo).toBe('REQUIERE_COLOGE');

    const detalle = await http().get(`${URL}/${id}`).set(await cabeceras('oficial.bim11'));
    expect(detalle.body.estado).toBe('BORRADOR');
  });
});
