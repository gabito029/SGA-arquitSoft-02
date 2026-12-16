// 007 (HU16, RF15): aviso de pedido inusual, informativo y accesible.
import { render, screen } from '@testing-library/react';
import { AvisoInusual, NotaItemInusual } from '../../src/componentes/AvisoInusual';
import { AVISO } from '../apoyo/aviso';

describe('AvisoInusual', () => {
  it('muestra el mensaje y el motivo de cada ítem como estado, no como error', () => {
    render(<AvisoInusual aviso={AVISO} />);
    const aviso = screen.getByRole('status');
    expect(aviso).toHaveTextContent('Pedido inusual');
    expect(aviso).toHaveTextContent(AVISO.mensaje);
    expect(aviso).toHaveTextContent('INT-001 — Ración de campaña:');
    expect(aviso).toHaveTextContent('Pide 10 veces más que el promedio de su unidad');
    expect(aviso).toHaveTextContent('usted decide si firma o rechaza');
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(aviso).not.toHaveClass('mensaje--error');
  });

  it('no muestra nada sin aviso o sin ítems', () => {
    const { container, rerender } = render(<AvisoInusual aviso={null} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<AvisoInusual aviso={{ ...AVISO, items: [] }} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<AvisoInusual aviso={undefined} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('la nota del ítem se anuncia como pedido inusual', () => {
    render(<NotaItemInusual motivo="Pide 5 veces más." />);
    expect(screen.getByText(/Pedido inusual:/)).toHaveClass('solo-lectores');
    expect(screen.getByText('Pide 5 veces más.')).toBeInTheDocument();
  });
});
