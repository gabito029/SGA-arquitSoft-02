// 006 (research R8): pantalla inicial y menú por rol.
import { inicioPorRol, menuPorRol } from '../../src/logica/navegacion';

describe('inicioPorRol', () => {
  it('almacenero → panel, administrador → ítems, los demás → bandeja', () => {
    expect(inicioPorRol('ALMACENERO')).toBe('/panel-almacen');
    expect(inicioPorRol('ADMINISTRADOR')).toBe('/items');
    expect(inicioPorRol('COMANDANTE_UNIDAD')).toBe('/bandeja');
    expect(inicioPorRol('JEFE_ALMACEN')).toBe('/bandeja');
    expect(inicioPorRol(undefined)).toBe('/bandeja');
  });
});

describe('menuPorRol', () => {
  it('el administrador ve ítems y verificar, sin bandeja', () => {
    expect(menuPorRol('ADMINISTRADOR').map((o) => o.ruta)).toEqual(['/items', '/verificar']);
  });

  it('el almacenero ve su panel como primera pestaña y el stock', () => {
    expect(menuPorRol('ALMACENERO').map((o) => o.ruta)).toEqual([
      '/panel-almacen',
      '/bandeja',
      '/stock',
      '/verificar',
    ]);
  });
});
