import { Info } from 'lucide-react';
import type { AvisoInusual as Aviso } from '../api/tipos';

interface Props {
  aviso: Aviso | null | undefined;
}

/**
 * Aviso de pedido inusual (007; HU16, RF15, ADR-014). Solo informa a quien revisa: no es un error
 * ni bloquea nada, por eso usa role="status" y un estilo informativo, no el de error.
 */
export function AvisoInusual({ aviso }: Props) {
  if (!aviso || aviso.items.length === 0) return null;
  return (
    <section className="aviso-inusual" role="status" aria-labelledby="titulo-aviso-inusual">
      <Info className="aviso-inusual__icono" aria-hidden="true" />
      <div>
        <h3 id="titulo-aviso-inusual" className="aviso-inusual__titulo">
          Pedido inusual
        </h3>
        <p>{aviso.mensaje}</p>
        <ul className="aviso-inusual__lista">
          {aviso.items.map((i) => (
            <li key={i.item_id}>
              <strong>
                {i.codigo} — {i.nombre}:
              </strong>{' '}
              {i.motivo}
            </li>
          ))}
        </ul>
        <p className="aviso-inusual__nota">
          Es una sugerencia del sistema: usted decide si firma o rechaza.
        </p>
      </div>
    </section>
  );
}

/** Nota corta junto al ítem marcado en la lista de ítems del detalle. */
export function NotaItemInusual({ motivo }: { motivo: string | undefined }) {
  if (!motivo) return null;
  return (
    <span className="item__inusual">
      <Info size={14} aria-hidden="true" />
      <span>
        <span className="solo-lectores">Pedido inusual: </span>
        {motivo}
      </span>
    </span>
  );
}
