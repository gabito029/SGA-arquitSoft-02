// Raíz de la interfaz: sesión, rutas y encabezado. Cada ruta protegida exige sesión y, si
// corresponde, el rol; el backend vuelve a validar rol y órgano en cada petición.
import { LucideProvider } from 'lucide-react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import type { ReactNode } from 'react';
import { RUTA_INGRESO, RutaProtegida } from './auth/RutaProtegida';
import { SesionProveedor, useSesion } from './auth/SesionContexto';
import { Encabezado } from './componentes/Encabezado';
import { MiResumen } from './componentes/MiResumen';
import { inicioPorRol, ROLES_ALMACEN, RUTA_ITEMS, RUTA_PANEL } from './logica/navegacion';
import { Bandeja } from './paginas/Bandeja';
import { DetalleSolicitud } from './paginas/DetalleSolicitud';
import { GestionItems } from './paginas/GestionItems';
import { InicioSesion, RUTA_BANDEJA } from './paginas/InicioSesion';
import { NuevaSolicitud } from './paginas/NuevaSolicitud';
import { PanelAlmacen } from './paginas/PanelAlmacen';
import { Stock } from './paginas/Stock';
import { VerificarDocumento } from './paginas/VerificarDocumento';

function Protegida({ children, soloOficial = false }: { children: ReactNode; soloOficial?: boolean }) {
  return (
    <RutaProtegida roles={soloOficial ? ['OFICIAL_LOGISTICA'] : undefined}>{children}</RutaProtegida>
  );
}

/** Rutas desconocidas: a la pantalla inicial del rol (006, research R8). */
function Inicio() {
  const { usuario } = useSesion();
  return <Navigate to={usuario ? inicioPorRol(usuario.rol) : RUTA_BANDEJA} replace />;
}

export function Rutas() {
  return (
    <>
      <Encabezado />
      <Routes>
        <Route path={RUTA_INGRESO} element={<InicioSesion />} />
        <Route
          path={RUTA_BANDEJA}
          element={
            <Protegida>
              <MiResumen />
              <Bandeja />
            </Protegida>
          }
        />
        <Route
          path="/solicitudes/nueva"
          element={
            <Protegida soloOficial>
              <NuevaSolicitud />
            </Protegida>
          }
        />
        <Route
          path="/solicitudes/:id"
          element={
            <Protegida>
              <DetalleSolicitud />
            </Protegida>
          }
        />
        <Route
          path="/stock"
          element={
            <RutaProtegida roles={ROLES_ALMACEN}>
              <Stock />
            </RutaProtegida>
          }
        />
        <Route
          path={RUTA_PANEL}
          element={
            <RutaProtegida roles={['ALMACENERO']}>
              <PanelAlmacen />
            </RutaProtegida>
          }
        />
        <Route
          path={RUTA_ITEMS}
          element={
            <RutaProtegida roles={['ADMINISTRADOR']}>
              <GestionItems />
            </RutaProtegida>
          }
        />
        <Route
          path="/verificar"
          element={
            <Protegida>
              <VerificarDocumento />
            </Protegida>
          }
        />
        <Route path="*" element={<Inicio />} />
      </Routes>
    </>
  );
}

export default function App() {
  return (
    <SesionProveedor>
      {/* Íconos de lucide-react (T107): mismo trazo y tamaño en toda la interfaz. */}
      <LucideProvider size={18} strokeWidth={1.75} className="icono">
        <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
          <Rutas />
        </BrowserRouter>
      </LucideProvider>
    </SesionProveedor>
  );
}
