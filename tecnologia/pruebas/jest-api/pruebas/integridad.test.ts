// Integridad (RF05, ADR-004; EQ-02): la verificación de firmas responde INTEGRA y el PDF firmado
// es AUTENTICO; con un byte cambiado, ALTERADO.
import type { Response } from 'superagent';
import { API, aprobada, cabeceras, http } from '../apoyo/api';

const URL = `${API}/requerimientos`;

// Lee el cuerpo como bytes (Supertest lo entregaría como texto).
function binario(respuesta: Response, listo: (error: Error | null, cuerpo: Buffer) => void) {
  const flujo = respuesta as unknown as NodeJS.ReadableStream;
  const partes: Buffer[] = [];
  flujo.on('data', (parte: Buffer) => partes.push(parte));
  flujo.on('end', () => listo(null, Buffer.concat(partes)));
}

async function verificarPdf(bytes: Buffer) {
  return http()
    .post(`${API}/documentos/verificacion`)
    .set(await cabeceras('auditor'))
    .set('Content-Type', 'application/pdf')
    .send(bytes);
}

describe('integridad de las firmas y del PDF', () => {
  let id: string;
  let pdf: Buffer;

  beforeAll(async () => {
    id = await aprobada([['INT-004', 1]]);
    const descarga = await http()
      .get(`${URL}/${id}/documento.pdf`)
      .set(await cabeceras('oficial.bim11'))
      .buffer(true)
      .parse(binario);
    expect(descarga.status).toBe(200);
    expect(descarga.headers['content-type']).toContain('application/pdf');
    pdf = descarga.body as Buffer;
  });

  test('la verificación de las firmas del requerimiento responde INTEGRA', async () => {
    const respuesta = await http().get(`${URL}/${id}/verificacion`).set(await cabeceras('auditor'));
    expect(respuesta.status).toBe(200);
    expect(respuesta.body.resultado).toBe('INTEGRA');
  });

  test('el PDF descargado tal cual es AUTENTICO', async () => {
    expect(pdf.subarray(0, 5).toString()).toBe('%PDF-');
    const respuesta = await verificarPdf(pdf);
    expect(respuesta.status).toBe(200);
    expect(respuesta.body.resultado).toBe('AUTENTICO');
  });

  test('el mismo PDF con un byte cambiado es ALTERADO', async () => {
    const alterado = Buffer.from(pdf);
    const medio = Math.floor(alterado.length / 2);
    alterado[medio] = alterado[medio] ^ 0x01;
    const respuesta = await verificarPdf(alterado);
    expect(respuesta.status).toBe(200);
    expect(respuesta.body.resultado).toBe('ALTERADO');
  });
});
