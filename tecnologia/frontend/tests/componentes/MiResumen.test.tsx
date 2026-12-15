// 006 (HU15): resumen personal arriba de la bandeja.
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { fijarToken } from '../../src/api/cliente';
import type { Usuario } from '../../src/api/tipos';
import { SesionProveedor } from '../../src/auth/SesionContexto';
import { MiResumen } from '../../src/componentes/MiResumen';
import { respuesta, simularFetch, token, USUARIO_OFICIAL } from '../apoyo/respuestas';

const RESUMEN = {
  estado_de_mi_nivel: 'PENDIENTE_VB_UNIDAD',
  esperan_mi_firma: 21,
  respondidas: 4,
  firmadas: 3,
  rechazadas: 1,
  totales_por_estado: {
    PENDIENTE_VB_UNIDAD: 21,
    PENDIENTE_CONFORMIDAD: 3,
    RECHAZADA: 1,
  },
  total: 25,
};

function renderizar(usuario: Usuario) {
  sessionStorage.setItem('sga.sesion', JSON.stringify({ token: token().access_token, usuario }));
  return render(
    <SesionProveedor>
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <MiResumen />
      </MemoryRouter>
    </SesionProveedor>,
  );
}

afterEach(() => {
  sessionStorage.clear();
  fijarToken(null);
});

describe('MiResumen', () => {
  it('muestra las que esperan mi firma, las que respondí y el total', async () => {
    const fetchSimulado = simularFetch(respuesta(200, RESUMEN));
    renderizar({ ...USUARIO_OFICIAL, rol: 'COMANDANTE_UNIDAD' });
    expect(await screen.findByText('Esperan mi firma')).toBeInTheDocument();
    expect(fetchSimulado.mock.calls[0][0]).toBe('/api/v1/reportes/resumen');
    expect(screen.getByText('21')).toBeInTheDocument();
    expect(screen.getByText('Firmadas por mí').previousSibling).toHaveTextContent('3');
    expect(screen.getByText('Rechazadas por mí').previousSibling).toHaveTextContent('1');
    expect(screen.getByText('Total que veo').previousSibling).toHaveTextContent('25');
  });

  it('las tarjetas de pendientes y total filtran la bandeja (research R8)', async () => {
    simularFetch(respuesta(200, RESUMEN));
    renderizar({ ...USUARIO_OFICIAL, rol: 'COMANDANTE_UNIDAD' });
    const pendientes = await screen.findByRole('link', {
      name: /Esperan mi firma/,
    });
    expect(pendientes).toHaveAttribute('href', '/bandeja?estado=PENDIENTE_VB_UNIDAD');
    expect(screen.getByRole('link', { name: /Total que veo/ })).toHaveAttribute('href', '/bandeja');
    // Firmadas y rechazadas son informativas: la bandeja no filtra por historial.
    expect(screen.queryByRole('link', { name: /Firmadas por mí/ })).not.toBeInTheDocument();
  });

  it('al oficial le muestra las actas pendientes', async () => {
    simularFetch(respuesta(200, { ...RESUMEN, estado_de_mi_nivel: 'EN_TRANSITO' }));
    renderizar(USUARIO_OFICIAL);
    expect(await screen.findByText('Esperan mi acta')).toBeInTheDocument();
  });

  it('no consulta ni muestra nada a roles sin resumen', async () => {
    const fetchSimulado = simularFetch();
    renderizar({ ...USUARIO_OFICIAL, rol: 'AUDITOR' });
    await waitFor(() => expect(fetchSimulado).not.toHaveBeenCalled());
    expect(screen.queryByText('Esperan mi firma')).not.toBeInTheDocument();
  });

  it('si la API falla no muestra nada', async () => {
    const fetchSimulado = simularFetch(respuesta(500, { codigo: 'ERROR', mensaje: 'x' }));
    const { container } = renderizar({
      ...USUARIO_OFICIAL,
      rol: 'JEFE_ALMACEN',
    });
    await waitFor(() => expect(fetchSimulado).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });
});
