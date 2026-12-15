// Incremento 006 (contracts/api.md, matriz EQ-01; contracts/operacion.md §4): control de acceso de
// los reportes y de la gestión de ítems, y la cabecera X-Instancia en éxitos y errores.
import { API, cabeceras, http, itemId, registrarYEnviar } from '../apoyo/api';

const PANEL = `${API}/reportes/panel-almacen`;
const RESUMEN = `${API}/reportes/resumen`;
const ITEMS = `${API}/catalogo/items`;

describe('reportes e ítems (006)', () => {
  test('sin sesión: 401 en los cinco endpoints nuevos, con X-Instancia', async () => {
    const id = await itemId('INT-001');
    const respuestas = await Promise.all([
      http().get(PANEL),
      http().get(RESUMEN),
      http().post(ITEMS).send({}),
      http().patch(`${ITEMS}/${id}`).send({ nombre: 'x' }),
      http().post(`${ITEMS}/${id}/desactivar`),
    ]);
    for (const r of respuestas) {
      expect(r.status).toBe(401);
      expect(r.headers['x-instancia']).toBeTruthy();
    }
  });

  test('cada rol solo usa lo suyo: 403 para los demás', async () => {
    const prohibidos: [string, string][] = [
      ['almacenero.sinte', RESUMEN],
      ['auditor', RESUMEN],
      ['admin', RESUMEN],
      ['cmdte.bim11', PANEL],
      ['auditor', PANEL],
      ['admin', PANEL],
    ];
    for (const [usuario, ruta] of prohibidos) {
      const r = await http().get(ruta).set(await cabeceras(usuario));
      expect([usuario, ruta, r.status]).toEqual([usuario, ruta, 403]);
      expect(r.headers['x-instancia']).toBeTruthy();
    }
    for (const usuario of ['oficial.bim11', 'almacenero.sinte', 'auditor']) {
      const r = await http().post(ITEMS).set(await cabeceras(usuario)).send({});
      expect([usuario, r.status]).toEqual([usuario, 403]);
    }
  });

  test('el almacenero ve el panel de su almacén', async () => {
    const r = await http().get(PANEL).set(await cabeceras('almacenero.sinte'));
    expect(r.status).toBe(200);
    expect(r.body.almacen.codigo).toBe('SINTE');
    expect(Object.keys(r.body).sort()).toEqual(
      ['alertas', 'almacen', 'despachos_recientes', 'por_despachar', 'stock'].sort(),
    );
    expect(r.headers['x-instancia']).toBeTruthy();
  });

  test('una solicitud enviada aparece en "esperan mi firma" del comandante', async () => {
    const auth = await cabeceras('cmdte.bim11');
    const antes = (await http().get(RESUMEN).set(auth)).body;
    await registrarYEnviar([['INT-001', 1]]);
    const despues = await http().get(RESUMEN).set(auth);
    expect(despues.status).toBe(200);
    expect(despues.body.estado_de_mi_nivel).toBe('PENDIENTE_VB_UNIDAD');
    expect(despues.body.esperan_mi_firma).toBe(antes.esperan_mi_firma + 1);
    expect(despues.body.total).toBe(antes.total + 1);
  });

  test('el administrador registra, edita y desactiva un ítem', async () => {
    const auth = await cabeceras('admin');
    const codigo = `ST-${Date.now().toString(36).toUpperCase()}`.slice(0, 20);
    const creado = await http().post(ITEMS).set(auth).send({
      codigo,
      nombre: 'Ítem de prueba Supertest',
      categoria: 'INTENDENCIA',
      unidad_medida: 'unidad',
      valor_unitario: '12.50',
    });
    expect(creado.status).toBe(201);
    const id = creado.body.id as string;

    const repetido = await http().post(ITEMS).set(auth).send({
      codigo,
      nombre: 'Otro',
      categoria: 'INTENDENCIA',
      unidad_medida: 'unidad',
      valor_unitario: '1.00',
    });
    expect([repetido.status, repetido.body.codigo]).toEqual([409, 'CODIGO_DUPLICADO']);

    const noEditable = await http().patch(`${ITEMS}/${id}`).set(auth).send({ codigo: 'OTRO-1' });
    expect([noEditable.status, noEditable.body.codigo]).toEqual([422, 'CAMPO_NO_EDITABLE']);

    const editado = await http().patch(`${ITEMS}/${id}`).set(auth).send({ valor_unitario: '13.00' });
    expect([editado.status, editado.body.valor_unitario]).toEqual([200, '13.00']);

    const desactivado = await http().post(`${ITEMS}/${id}/desactivar`).set(auth);
    expect([desactivado.status, desactivado.body.activo]).toEqual([200, false]);
    const activos = await http()
      .get(ITEMS)
      .set(await cabeceras('oficial.bim11'));
    expect((activos.body as { codigo: string }[]).map((i) => i.codigo)).not.toContain(codigo);
  });
});
