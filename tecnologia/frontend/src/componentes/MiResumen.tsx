// Resumen personal arriba de la bandeja (incremento 006, HU15/RF14): cuántas solicitudes esperan
// la firma del usuario y cuántas ya respondió, sobre todas las que ve (no solo la página).
// Solo para los roles que firman; si la API falla, no se muestra (la bandeja sigue funcionando).
// Tocar "Esperan mi firma" filtra la bandeja por el estado de su nivel; "Total" quita el filtro.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { resumenSolicitudes, type ResumenSolicitudes } from '../api/reportes';
import type { Rol } from '../api/tipos';
import { useSesion } from '../auth/SesionContexto';
import { enlaceBandeja } from '../logica/resumen';

export const ROLES_CON_RESUMEN: readonly Rol[] = [
  'OFICIAL_LOGISTICA',
  'COMANDANTE_UNIDAD',
  'JEFE_LOGISTICA_GU',
  'JEFE_LOGISTICA_COLOGE',
  'JEFE_ALMACEN',
];

export function MiResumen() {
  const { usuario } = useSesion();
  const [datos, setDatos] = useState<ResumenSolicitudes | null>(null);
  const aplica = usuario ? ROLES_CON_RESUMEN.includes(usuario.rol) : false;

  useEffect(() => {
    if (!aplica) return undefined;
    let vigente = true;
    resumenSolicitudes()
      .then((r) => {
        if (vigente) setDatos(r);
      })
      .catch(() => {
        if (vigente) setDatos(null);
      });
    return () => {
      vigente = false;
    };
  }, [aplica]);

  if (!aplica || !datos) return null;
  const esOficial = usuario?.rol === 'OFICIAL_LOGISTICA';
  return (
    <section className="contenedor contenedor--ancho mi-resumen" aria-labelledby="titulo-mi-resumen">
      <h3 id="titulo-mi-resumen" className="solo-lectores">
        Mi resumen
      </h3>
      <ul className="resumen__lista">
        <li className="resumen__tarjeta resumen__tarjeta--pendiente">
          <Link className="resumen__enlace" to={enlaceBandeja(datos.estado_de_mi_nivel)}>
            <span className="resumen__cantidad">{datos.esperan_mi_firma}</span>
            <span className="resumen__etiqueta">
              {esOficial ? 'Esperan mi acta' : 'Esperan mi firma'}
            </span>
          </Link>
        </li>
        <li className="resumen__tarjeta resumen__tarjeta--aprobada">
          <span className="resumen__cantidad">{datos.firmadas}</span>
          <span className="resumen__etiqueta">Firmadas por mí</span>
        </li>
        <li className="resumen__tarjeta resumen__tarjeta--rechazada">
          <span className="resumen__cantidad">{datos.rechazadas}</span>
          <span className="resumen__etiqueta">Rechazadas por mí</span>
        </li>
        <li className="resumen__tarjeta resumen__tarjeta--neutral">
          <Link className="resumen__enlace" to={enlaceBandeja(null)}>
            <span className="resumen__cantidad">{datos.total}</span>
            <span className="resumen__etiqueta">Total que veo</span>
          </Link>
        </li>
      </ul>
    </section>
  );
}
