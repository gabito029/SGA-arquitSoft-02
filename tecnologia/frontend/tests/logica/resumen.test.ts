// 006 (HU15, research R8): tarjetas del resumen → filtro de la bandeja.
import { enlaceBandeja, estadoDeLaUrl } from '../../src/logica/resumen';

describe('enlaceBandeja', () => {
  it('lleva el estado del nivel del usuario como filtro', () => {
    expect(enlaceBandeja('PENDIENTE_VB_UNIDAD')).toBe('/bandeja?estado=PENDIENTE_VB_UNIDAD');
  });

  it('sin estado, la bandeja sin filtro', () => {
    expect(enlaceBandeja(null)).toBe('/bandeja');
    expect(enlaceBandeja(undefined)).toBe('/bandeja');
    expect(enlaceBandeja('')).toBe('/bandeja');
  });
});

describe('estadoDeLaUrl', () => {
  const permitidos = ['PENDIENTE_APROBACION', 'APROBADA'] as const;

  it('acepta un estado que el usuario puede filtrar', () => {
    expect(estadoDeLaUrl('APROBADA', permitidos)).toBe('APROBADA');
  });

  it('ignora valores ausentes, inventados o fuera de su rol', () => {
    expect(estadoDeLaUrl(null, permitidos)).toBe('');
    expect(estadoDeLaUrl('CUALQUIERA', permitidos)).toBe('');
    expect(estadoDeLaUrl('BORRADOR', permitidos)).toBe('');
  });
});
