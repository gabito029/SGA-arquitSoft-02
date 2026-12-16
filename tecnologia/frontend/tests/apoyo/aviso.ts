// Aviso de pedido inusual ficticio (007) para las pruebas.
import type { AvisoInusual } from '../../src/api/tipos';

export const AVISO: AvisoInusual = {
  mensaje:
    'Esta solicitud pide cantidades inusuales en 1 ítem. Revísela con cuidado antes de firmar.',
  modelo_version: '2026-12-15T21:00:00Z-n448',
  evaluado_en: '2026-12-15T21:05:12Z',
  items: [
    {
      item_id: 'aaaaaaaa-0000-0000-0000-000000000001',
      codigo: 'INT-001',
      nombre: 'Ración de campaña',
      variable: 'CANTIDAD',
      pedido: '400',
      promedio: '40.00',
      factor: '10.00',
      referencia: 'UNIDAD',
      motivo:
        'Pide 10 veces más que el promedio de su unidad para este ítem (promedio: 40; pedido: 400).',
    },
  ],
};
