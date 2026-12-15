// 006 (HU11): validación del formulario de ítems (data-model.md §4).
import {
  MENSAJES_ITEM,
  normalizarCodigo,
  normalizarValor,
  validarItem,
} from '../../src/logica/validacionItem';

const VALIDO = {
  codigo: 'INT-011',
  nombre: 'Linterna táctica',
  unidad_medida: 'unidad',
  valor_unitario: '95.00',
};

describe('validarItem', () => {
  it('un ítem completo no tiene errores', () => {
    expect(validarItem(VALIDO)).toEqual({});
  });

  it('el código acepta minúsculas (se normaliza) y rechaza otros caracteres o largos', () => {
    expect(validarItem({ ...VALIDO, codigo: ' int-011 ' })).toEqual({});
    for (const codigo of ['IN', 'INT 011', 'INT_011', 'A'.repeat(21), '']) {
      expect(validarItem({ ...VALIDO, codigo }).codigo).toBe(MENSAJES_ITEM.codigo);
    }
  });

  it('al editar no revisa el código', () => {
    expect(validarItem({ ...VALIDO, codigo: '' }, true)).toEqual({});
  });

  it('nombre de 3 a 120 caracteres y unidad de 1 a 20', () => {
    expect(validarItem({ ...VALIDO, nombre: 'ab' }).nombre).toBe(MENSAJES_ITEM.nombre);
    expect(validarItem({ ...VALIDO, nombre: 'x'.repeat(121) }).nombre).toBe(MENSAJES_ITEM.nombre);
    expect(validarItem({ ...VALIDO, nombre: 'abc' }).nombre).toBeUndefined();
    expect(validarItem({ ...VALIDO, unidad_medida: '  ' }).unidad_medida).toBe(
      MENSAJES_ITEM.unidad_medida,
    );
    expect(validarItem({ ...VALIDO, unidad_medida: 'x'.repeat(21) }).unidad_medida).toBe(
      MENSAJES_ITEM.unidad_medida,
    );
  });

  it('valor mayor o igual que 0 con 2 decimales como máximo', () => {
    for (const valor of ['-1', '1.234', 'abc', '', '1e3']) {
      expect(validarItem({ ...VALIDO, valor_unitario: valor }).valor_unitario).toBe(
        MENSAJES_ITEM.valor_unitario,
      );
    }
    for (const valor of ['0', '95', '95.5', '95,50']) {
      expect(validarItem({ ...VALIDO, valor_unitario: valor }).valor_unitario).toBeUndefined();
    }
  });
});

describe('normalización', () => {
  it('código en mayúsculas sin espacios', () => {
    expect(normalizarCodigo('  mg-005 ')).toBe('MG-005');
  });

  it('valor con 2 decimales y punto', () => {
    expect(normalizarValor('95,5')).toBe('95.50');
    expect(normalizarValor('0')).toBe('0.00');
    expect(normalizarValor('x')).toBeNull();
  });
});
