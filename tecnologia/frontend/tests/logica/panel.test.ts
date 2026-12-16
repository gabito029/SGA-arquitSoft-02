// 006 (HU14): orden del stock, nivel de la barra y despachos del día en el panel del almacenero.
import type { LineaStockPanel } from '../../src/api/reportes';
import { despachosDeHoy, nivelStock, ordenarStock } from '../../src/logica/panel';

function linea(codigo: string, cantidad: number, umbral: number, bajo: boolean): LineaStockPanel {
  return {
    item: { id: codigo, codigo, nombre: codigo, unidad_medida: 'unidad' },
    cantidad,
    umbral,
    bajo_umbral: bajo,
  };
}

describe('ordenarStock', () => {
  it('pone primero los bajo umbral y, dentro de cada grupo, los de menor proporción', () => {
    const orden = ordenarStock([
      linea('INT-004', 50, 10, false),
      linea('INT-001', 4, 10, true),
      linea('INT-003', 12, 10, false),
      linea('INT-002', 1, 10, true),
      linea('INT-009', 30, 0, false),
      linea('INT-005', 12, 10, false),
    ]).map((s) => s.item.codigo);
    expect(orden).toEqual(['INT-002', 'INT-001', 'INT-003', 'INT-005', 'INT-004', 'INT-009']);
  });

  it('no modifica la lista original', () => {
    const original = [linea('B', 5, 1, false), linea('A', 0, 1, true)];
    ordenarStock(original);
    expect(original[0].item.codigo).toBe('B');
  });
});

describe('nivelStock', () => {
  it('la escala llega al doble del umbral y se recorta entre 0 y 100', () => {
    expect(nivelStock(10, 10)).toBe(50);
    expect(nivelStock(5, 10)).toBe(25);
    expect(nivelStock(40, 10)).toBe(100);
    expect(nivelStock(0, 10)).toBe(0);
    expect(nivelStock(-3, 10)).toBe(0);
  });

  it('sin umbral, llena si hay stock y vacía si no', () => {
    expect(nivelStock(7, 0)).toBe(100);
    expect(nivelStock(0, 0)).toBe(0);
  });
});

describe('despachosDeHoy', () => {
  it('cuenta solo los despachos con la fecha local de hoy', () => {
    const ahora = new Date(2026, 11, 16, 15, 0);
    const despachos = [
      { despachado_en: new Date(2026, 11, 16, 9, 30).toISOString() },
      { despachado_en: new Date(2026, 11, 16, 0, 5).toISOString() },
      { despachado_en: new Date(2026, 11, 15, 23, 59).toISOString() },
      { despachado_en: new Date(2025, 11, 16, 10, 0).toISOString() },
      { despachado_en: new Date(2026, 10, 16, 10, 0).toISOString() },
    ];
    expect(despachosDeHoy(despachos, ahora)).toBe(2);
  });

  it('usa la fecha actual si no se indica', () => {
    expect(despachosDeHoy([{ despachado_en: new Date().toISOString() }])).toBe(1);
  });
});
