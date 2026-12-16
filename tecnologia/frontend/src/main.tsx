import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
// Fuentes del sistema de diseño, servidas desde el propio sitio (paquetes @fontsource, sin CDN).
import '@fontsource/red-hat-display/latin-600.css';
import '@fontsource/red-hat-display/latin-700.css';
import '@fontsource/commissioner/latin-400.css';
import '@fontsource/commissioner/latin-600.css';
import '@fontsource/commissioner/latin-700.css';
import '@fontsource/red-hat-mono/latin-400.css';
import '@fontsource/red-hat-mono/latin-500.css';
import '@fontsource/red-hat-mono/latin-700.css';
import './estilos.css';

const raiz = document.getElementById('root');
if (!raiz) {
  throw new Error('No se encontró el elemento #root');
}

createRoot(raiz).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
