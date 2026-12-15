// 006 (HU11): cliente de la gestión de ítems.
import {
  desactivarItem,
  editarItem,
  listarTodosLosItems,
  registrarItem,
} from '../../src/api/items';
import { ITEM_INT_1 } from '../apoyo/catalogo';
import { respuesta, simularFetch } from '../apoyo/respuestas';

describe('api de ítems', () => {
  it('lista también los desactivados', async () => {
    const fetchSimulado = simularFetch(respuesta(200, [ITEM_INT_1]));
    expect(await listarTodosLosItems()).toEqual([ITEM_INT_1]);
    expect(fetchSimulado.mock.calls[0][0]).toBe('/api/v1/catalogo/items?incluir_inactivos=true');
  });

  it('registra con POST, edita con PATCH y desactiva con POST', async () => {
    const fetchSimulado = simularFetch(
      respuesta(201, ITEM_INT_1),
      respuesta(200, ITEM_INT_1),
      respuesta(200, { ...ITEM_INT_1, activo: false }),
    );
    await registrarItem({
      codigo: 'INT-011',
      nombre: 'Linterna',
      categoria: 'INTENDENCIA',
      unidad_medida: 'unidad',
      valor_unitario: '95.00',
    });
    await editarItem('i1', { nombre: 'Linterna táctica' });
    expect((await desactivarItem('i1')).activo).toBe(false);

    const llamadas = fetchSimulado.mock.calls.map(([url, init]) => [url, init.method, init.body]);
    expect(llamadas).toEqual([
      [
        '/api/v1/catalogo/items',
        'POST',
        JSON.stringify({
          codigo: 'INT-011',
          nombre: 'Linterna',
          categoria: 'INTENDENCIA',
          unidad_medida: 'unidad',
          valor_unitario: '95.00',
        }),
      ],
      ['/api/v1/catalogo/items/i1', 'PATCH', JSON.stringify({ nombre: 'Linterna táctica' })],
      ['/api/v1/catalogo/items/i1/desactivar', 'POST', undefined],
    ]);
  });
});
