// Stock del almacén del usuario (T072): tabla paginada para JEFE_ALMACEN y ALMACENERO.
import { ArrowLeft, ChevronLeft, ChevronRight, Warehouse } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, ErrorApi } from '../api/cliente';
import type { Stock as FilaStock } from '../api/tipos';
import { Cargando } from '../componentes/Cargando';
import { Mensaje } from '../componentes/Mensaje';
import { cantidadConUnidad } from '../logica/formato';
import { MENSAJE_GENERICO } from '../logica/mensajes';

interface PaginaStock {
  items: FilaStock[];
  total: number;
  page: number;
  size: number;
}

const TAMANO_PAGINA = 20;

export function Stock() {
  const [pagina, setPagina] = useState(1);
  const [datos, setDatos] = useState<PaginaStock | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let vigente = true;
    setError(null);
    api
      .get<PaginaStock>('/inventario/stock', { page: pagina, size: TAMANO_PAGINA })
      .then((r) => {
        if (vigente) setDatos(r);
      })
      .catch((e: unknown) => {
        if (vigente) setError(e instanceof ErrorApi ? e.message : MENSAJE_GENERICO);
      });
    return () => {
      vigente = false;
    };
  }, [pagina]);

  const totalPaginas = datos ? Math.max(1, Math.ceil(datos.total / datos.size)) : 1;

  return (
    <main className="contenedor contenedor--ancho">
      <Link className="volver" to="/bandeja">
        <ArrowLeft size={16} />
        Volver a la bandeja
      </Link>
      <div className="barra">
        <div>
          <p className="antetitulo">Inventario</p>
          <div className="barra__titulo">
            <Warehouse size={24} />
            <h2>Stock del almacén</h2>
          </div>
          <p className="barra__subtitulo">Existencias registradas de cada ítem en su almacén.</p>
        </div>
      </div>
      {error ? <Mensaje tipo="error">{error}</Mensaje> : null}
      {!datos && !error ? <Cargando /> : null}
      {datos && datos.items.length === 0 ? <p>El almacén no tiene stock registrado.</p> : null}
      {datos && datos.items.length > 0 ? (
        <div className="tabla-contenedor">
          <table className="tabla tabla--inventario">
            <thead>
              <tr>
                <th scope="col">Código</th>
                <th scope="col">Ítem</th>
                <th scope="col" className="celda--numero">
                  Cantidad
                </th>
              </tr>
            </thead>
            <tbody>
              {datos.items.map((s) => (
                <tr key={s.item.id}>
                  <td className="celda--codigo">{s.item.codigo}</td>
                  <td>{s.item.nombre}</td>
                  <td className="celda--numero">
                    {cantidadConUnidad(s.cantidad, s.item.unidad_medida)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {datos && totalPaginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          <button
            type="button"
            className="boton--secundario"
            disabled={pagina <= 1}
            onClick={() => setPagina(pagina - 1)}
          >
            <ChevronLeft size={18} />
            Anterior
          </button>
          <span>
            Página {pagina} de {totalPaginas}
          </span>
          <button
            type="button"
            className="boton--secundario"
            disabled={pagina >= totalPaginas}
            onClick={() => setPagina(pagina + 1)}
          >
            Siguiente
            <ChevronRight size={18} />
          </button>
        </nav>
      ) : null}
    </main>
  );
}
