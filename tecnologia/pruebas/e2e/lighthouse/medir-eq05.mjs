// EQ-05 (usabilidad): Lighthouse en modo celular sobre las tres pantallas de docs/ (inicio de
// sesión, registro de solicitud y bandeja), con 80 o más en accesibilidad y buenas prácticas.
// Incremento 003, research §5 y constitución v1.4.0 (principio VII): se usa el paquete lighthouse
// (el mismo de la CLI y de DevTools) por su API de Node sobre una pestaña con la sesión iniciada,
// porque la sesión del SGA vive en sessionStorage y la CLI abriría otra pestaña sin ella.
//
// Uso (desde tecnologia/pruebas/e2e, con Docker Compose levantado):
//   CONTRASENA_DEMO=... node lighthouse/medir-eq05.mjs
// Variables: E2E_URL (http://localhost:8080), EQ05_SALIDA (../../../evidencias/EQ-05).
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import lighthouse from 'lighthouse';
import { chromium } from '@playwright/test';
import puppeteer from 'puppeteer-core';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const BASE = process.env.E2E_URL ?? 'http://localhost:8080';
const SALIDA = path.resolve(process.env.EQ05_SALIDA ?? path.join(AQUI, '../../../../evidencias/EQ-05'));
const USUARIO = 'oficial.bim11';
const UMBRAL = 80;
const CONTRASENA = process.env.CONTRASENA_DEMO;
if (!CONTRASENA) {
  console.error('Falta CONTRASENA_DEMO (contraseña de los usuarios de demostración).');
  process.exit(2);
}

const PANTALLAS = [
  { nombre: 'inicio-sesion', ruta: '/ingresar', conSesion: false, titulo: 'Inicio de sesión' },
  { nombre: 'nueva-solicitud', ruta: '/solicitudes/nueva', conSesion: true, titulo: 'Registro de solicitud' },
  { nombre: 'bandeja', ruta: '/bandeja', conSesion: true, titulo: 'Bandeja de firmas' },
];

// Modo celular por defecto de Lighthouse (Moto G Power, red 4G lenta simulada).
const OPCIONES = {
  output: ['html', 'json'],
  logLevel: 'error',
  formFactor: 'mobile',
  screenEmulation: { mobile: true, width: 412, height: 823, deviceScaleFactor: 1.75, disabled: false },
  onlyCategories: ['accessibility', 'best-practices', 'performance', 'seo'],
  disableStorageReset: true,
  locale: 'es',
};

async function iniciarSesion(pagina) {
  await pagina.goto(`${BASE}/ingresar`, { waitUntil: 'networkidle0' });
  await pagina.type('#usuario', USUARIO);
  await pagina.type('#contrasena', CONTRASENA);
  await Promise.all([
    pagina.waitForFunction(() => location.pathname === '/bandeja'),
    pagina.click('button[type="submit"]'),
  ]);
}

async function contarCampos(pagina) {
  await pagina.goto(`${BASE}/solicitudes/nueva`, { waitUntil: 'networkidle0' });
  // Campos que el usuario completa en el formulario (EQ-05: máximo 5).
  return pagina.$$eval('form input:not([type="hidden"]), form select, form textarea', (c) => c.length);
}

const puntaje = (lhr, categoria) => Math.round((lhr.categories[categoria]?.score ?? 0) * 100);

async function main() {
  await mkdir(SALIDA, { recursive: true });
  const navegador = await puppeteer.launch({
    executablePath: chromium.executablePath(),
    headless: true,
    args: ['--no-sandbox', '--ignore-certificate-errors'],
  });
  const resultados = [];
  try {
    const pagina = await navegador.newPage();
    const puerto = Number(new URL(navegador.wsEndpoint()).port);
    let campos = null;
    let version = '';

    for (const pantalla of PANTALLAS) {
      if (pantalla.conSesion) {
        const sesion = await pagina.evaluate(() => sessionStorage.length).catch(() => 0);
        if (!sesion || !pagina.url().startsWith(BASE)) await iniciarSesion(pagina);
        if (pantalla.nombre === 'nueva-solicitud' && campos === null) campos = await contarCampos(pagina);
      } else {
        await pagina.goto(BASE, { waitUntil: 'networkidle0' });
        await pagina.evaluate(() => sessionStorage.clear());
      }
      const resultado = await lighthouse(`${BASE}${pantalla.ruta}`, { ...OPCIONES, port: puerto }, undefined, pagina);
      const [html, json] = resultado.report;
      await writeFile(path.join(SALIDA, `${pantalla.nombre}.report.html`), html);
      await writeFile(path.join(SALIDA, `${pantalla.nombre}.report.json`), json);
      const { lhr } = resultado;
      version = lhr.lighthouseVersion;
      const fila = {
        pantalla: pantalla.titulo,
        url: lhr.finalDisplayedUrl,
        accesibilidad: puntaje(lhr, 'accessibility'),
        buenas_practicas: puntaje(lhr, 'best-practices'),
        rendimiento: puntaje(lhr, 'performance'),
        seo: puntaje(lhr, 'seo'),
      };
      fila.cumple = fila.accesibilidad >= UMBRAL && fila.buenas_practicas >= UMBRAL;
      fila.auditorias_fallidas = Object.values(lhr.audits)
        .filter((a) => a.score !== null && a.score < 1 && a.scoreDisplayMode === 'binary')
        .map((a) => a.id);
      resultados.push(fila);
      console.log(
        `${fila.pantalla}: accesibilidad ${fila.accesibilidad}, buenas prácticas ${fila.buenas_practicas}` +
          ` (rendimiento ${fila.rendimiento}, SEO ${fila.seo}) → ${fila.cumple ? 'cumple' : 'NO cumple'}`,
      );
    }

    const resumen = {
      escenario: 'EQ-05 usabilidad: registro desde un celular (incremento 003)',
      herramienta: `Lighthouse ${version} (API de Node, modo celular)`,
      fecha: new Date().toISOString(),
      base: BASE,
      usuario: USUARIO,
      umbral: UMBRAL,
      campos_formulario_registro: campos,
      campos_maximo: 5,
      pantallas: resultados,
      cumple: resultados.every((r) => r.cumple) && campos !== null && campos <= 5,
    };
    await writeFile(path.join(SALIDA, 'resumen-eq05.json'), JSON.stringify(resumen, null, 2) + '\n');
    console.log(`Campos del formulario de registro: ${campos} (máximo 5)`);
    console.log(`EQ-05 ${resumen.cumple ? 'CUMPLE' : 'NO CUMPLE'} · reportes en ${SALIDA}`);
    process.exitCode = resumen.cumple ? 0 : 1;
  } finally {
    await navegador.close();
  }
}

await main();
