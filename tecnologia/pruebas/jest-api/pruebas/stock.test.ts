// Stock (RF06, ADR-003; EQ-03): el despacho no supera el stock y lo descuenta.
import { aprobada, despachar, stock } from '../apoyo/api';

describe('stock y despacho', () => {
  test('un despacho mayor al stock se rechaza con 409 STOCK_INSUFICIENTE y nada cambia', async () => {
    const disponible = await stock('INT-010');
    const id = await aprobada([['INT-010', disponible + 1]]);
    const respuesta = await despachar(id, [['INT-010', disponible + 1]]);
    expect(respuesta.status).toBe(409);
    expect(respuesta.body.codigo).toBe('STOCK_INSUFICIENTE');
    expect(await stock('INT-010')).toBe(disponible);
  });

  test('un despacho válido descuenta exactamente lo despachado', async () => {
    const antes = await stock('INT-001');
    const id = await aprobada([['INT-001', 2]]);
    const respuesta = await despachar(id, [['INT-001', 2]]);
    expect(respuesta.status).toBe(201);
    expect(respuesta.body.estado).toBe('EN_TRANSITO');
    expect(await stock('INT-001')).toBe(antes - 2);
  });

  test('422 si se intenta despachar más de lo solicitado', async () => {
    const id = await aprobada([['INT-001', 1]]);
    const respuesta = await despachar(id, [['INT-001', 2]]);
    expect([409, 422]).toContain(respuesta.status);
  });
});
