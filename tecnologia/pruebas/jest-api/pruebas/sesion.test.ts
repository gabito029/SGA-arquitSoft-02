// Inicio de sesión y autenticación (HU01, RF01; ADR-006; EQ-01).
import { API, cabeceras, contrasenaDemo, http } from '../apoyo/api';

describe('inicio de sesión', () => {
  test('200 con credenciales válidas: token y perfil sin la contraseña', async () => {
    const respuesta = await http()
      .post(`${API}/auth/login`)
      .send({ usuario: 'oficial.bim11', contrasena: contrasenaDemo() });
    expect(respuesta.status).toBe(200);
    expect(respuesta.body.token_type).toBe('bearer');
    expect(respuesta.body.access_token).toEqual(expect.any(String));
    expect(respuesta.body.usuario).toMatchObject({ usuario: 'oficial.bim11', rol: 'OFICIAL_LOGISTICA' });
    expect(respuesta.body.usuario).not.toHaveProperty('hash_contrasena');
  });

  test('401 con una contraseña incorrecta', async () => {
    const respuesta = await http()
      .post(`${API}/auth/login`)
      .send({ usuario: 'oficial.bim11', contrasena: `${contrasenaDemo()}-incorrecta` });
    expect(respuesta.status).toBe(401);
    expect(respuesta.body.access_token).toBeUndefined();
  });

  test('401 con un usuario que no existe (sin revelar cuál dato falló)', async () => {
    const respuesta = await http()
      .post(`${API}/auth/login`)
      .send({ usuario: 'no.existe', contrasena: contrasenaDemo() });
    expect(respuesta.status).toBe(401);
  });

  test('401 sin token y con un token inválido', async () => {
    expect((await http().get(`${API}/requerimientos`)).status).toBe(401);
    const falso = await http().get(`${API}/requerimientos`).set({ Authorization: 'Bearer x.y.z' });
    expect(falso.status).toBe(401);
  });

  test('el perfil autenticado devuelve el rol y el órgano', async () => {
    const respuesta = await http().get(`${API}/auth/me`).set(await cabeceras('jlog.1de'));
    expect(respuesta.status).toBe(200);
    expect(respuesta.body.rol).toBe('JEFE_LOGISTICA_GU');
    expect(respuesta.body.organo.codigo).toBe('1DE');
  });
});
