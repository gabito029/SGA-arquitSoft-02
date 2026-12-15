// Panel del almacenero (incremento 006, HU14/RF13/RF09): stock con umbral, alertas, aprobadas
// por despachar y últimos despachos de su almacén, en una sola vista.
import { AlertTriangle, LayoutDashboard, RefreshCw } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ErrorApi } from '../api/cliente';
import { panelAlmacen, type PanelAlmacenDatos } from '../api/reportes';
import { Cargando } from '../componentes/Cargando';
import { Mensaje } from '../componentes/Mensaje';
import { cantidadConUnidad, fechaHora, formatoSoles } from '../logica/formato';
import { MENSAJE_GENERICO } from '../logica/mensajes';

function momento(iso: string | null): string {
  if (!iso) return '—';
  const { fecha, hora } = fechaHora(iso);
  return `${fecha} ${hora}`;
}

export function PanelAlmacen() {
  const [datos, setDatos] = useState<PanelAlmacenDatos | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [recarga, setRecarga] = useState(0);

  useEffect(() => {
    let vigente = true;
    setError(null);
    panelAlmacen()
      .then((r) => {
        if (vigente) setDatos(r);
      })
      .catch((e: unknown) => {
        if (vigente) setError(e instanceof ErrorApi ? e.message : MENSAJE_GENERICO);
      });
    return () => {
      vigente = false;
    };
  }, [recarga]);

  return (
    <main className="contenedor">
      <div className="barra">
        <div>
          <p className="antetitulo">{datos?.almacen?.nombre ?? 'Almacén'}</p>
          <div className="barra__titulo">
            <LayoutDashboard size={24} />
            <h2>Panel del almacén</h2>
          </div>
        </div>
        {/* El panel no usa caché (DV-11): Actualizar vuelve a leer el estado actual. */}
        <button
          type="button"
          className="boton--secundario"
          onClick={() => {
            setDatos(null);
            setRecarga((n) => n + 1);
          }}
        >
          <RefreshCw size={18} />
          Actualizar
        </button>
      </div>
      {error ? <Mensaje tipo="error">{error}</Mensaje> : null}
      {!datos && !error ? <Cargando /> : null}
      {datos && !datos.almacen ? <p>Su usuario no tiene un almacén asignado.</p> : null}
      {datos?.almacen ? (
        <>
          <section aria-labelledby="titulo-alertas">
            <h3 id="titulo-alertas">Alertas de stock</h3>
            {datos.alertas.length === 0 ? (
              <p>Ningún material está por debajo de su umbral.</p>
            ) : (
              <ul className="lista-alertas">
                {datos.alertas.map((a) => (
                  <li key={a.item.id}>
                    <AlertTriangle size={16} aria-hidden />
                    {a.item.codigo} {a.item.nombre}: quedan{' '}
                    {cantidadConUnidad(a.cantidad, a.item.unidad_medida)} (umbral {a.umbral})
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section aria-labelledby="titulo-por-despachar">
            <h3 id="titulo-por-despachar">Por despachar</h3>
            {datos.por_despachar.length === 0 ? (
              <p>No hay solicitudes aprobadas esperando despacho.</p>
            ) : (
              <div className="tabla-contenedor">
                <table className="tabla">
                  <thead>
                    <tr>
                      <th scope="col">Solicitud</th>
                      <th scope="col">Unidad</th>
                      <th scope="col">Monto</th>
                      <th scope="col">Aprobada</th>
                    </tr>
                  </thead>
                  <tbody>
                    {datos.por_despachar.map((p) => (
                      <tr key={p.id}>
                        <td>
                          <Link to={`/solicitudes/${p.id}`}>{p.codigo}</Link>
                        </td>
                        <td>{p.unidad}</td>
                        <td>{p.monto_total ? formatoSoles(p.monto_total) : '—'}</td>
                        <td>{momento(p.aprobada_en)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section aria-labelledby="titulo-stock">
            <h3 id="titulo-stock">Stock</h3>
            <div className="tabla-contenedor">
              <table className="tabla">
                <thead>
                  <tr>
                    <th scope="col">Código</th>
                    <th scope="col">Ítem</th>
                    <th scope="col">Cantidad</th>
                    <th scope="col">Umbral</th>
                  </tr>
                </thead>
                <tbody>
                  {datos.stock.map((s) => (
                    <tr key={s.item.id} className={s.bajo_umbral ? 'fila--alerta' : undefined}>
                      <td>{s.item.codigo}</td>
                      <td>{s.item.nombre}</td>
                      <td>{cantidadConUnidad(s.cantidad, s.item.unidad_medida)}</td>
                      <td>{s.umbral}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section aria-labelledby="titulo-despachos">
            <h3 id="titulo-despachos">Despachos recientes</h3>
            {datos.despachos_recientes.length === 0 ? (
              <p>Todavía no hay despachos.</p>
            ) : (
              <ul className="lista-despachos">
                {datos.despachos_recientes.map((d) => (
                  <li key={`${d.id}-${d.despachado_en}`}>
                    <Link to={`/solicitudes/${d.id}`}>{d.codigo}</Link> · {d.unidad} ·{' '}
                    {momento(d.despachado_en)} · {d.despachado_por}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      ) : null}
    </main>
  );
}
