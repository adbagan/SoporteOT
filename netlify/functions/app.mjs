// Toda la web en Netlify pasa por aquí: sin la contraseña no se entrega nada.
import { createHash, timingSafeEqual } from 'node:crypto';
import crearApi from '../../api.js';
import pagina from '../pagina.mjs';

const huella = texto => createHash('sha256').update(texto).digest();

const responder = (status, tipo, cuerpo, extra = {}) => new Response(cuerpo, {
  status,
  headers: { 'Content-Type': `${tipo}; charset=utf-8`, 'Cache-Control': 'no-store', ...extra },
});

export default async req => {
  const { API_URL, API_KEY, APP_PASSWORD } = process.env;
  if (!API_URL || !API_KEY || !APP_PASSWORD) {
    return responder(503, 'text/plain', 'Faltan variables en Netlify: API_URL, API_KEY o APP_PASSWORD');
  }
  // El navegador pide usuario y contraseña; el usuario puede ser cualquiera.
  const [tipo, dato = ''] = (req.headers.get('authorization') || '').split(' ');
  const credencial = Buffer.from(dato, 'base64').toString('utf8');
  const clave = credencial.slice(credencial.indexOf(':') + 1);
  if (tipo !== 'Basic' || !timingSafeEqual(huella(clave), huella(APP_PASSWORD))) {
    return responder(401, 'text/plain', 'Se necesita la contraseña',
      { 'WWW-Authenticate': 'Basic realm="SoporteOT", charset="UTF-8"' });
  }

  const ruta = new URL(req.url).pathname;
  if (ruta === '/') return responder(200, 'text/html', pagina);
  const { ENDPOINTS, traer, config } = crearApi({ API_URL, API_KEY }, 'las variables de Netlify');
  if (ruta === '/api/config') return responder(200, 'application/json', JSON.stringify(config()));
  const nombre = ruta.startsWith('/api/') ? ruta.slice(5) : '';
  if (Object.hasOwn(ENDPOINTS, nombre)) {
    try {
      return responder(200, 'application/json', JSON.stringify(await traer(ENDPOINTS[nombre])));
    } catch (e) {
      console.error(e.message);
      return responder(502, 'application/json', JSON.stringify({ error: e.message }));
    }
  }
  return responder(404, 'text/plain', 'No encontrado');
};

export const config = { path: '/*' };
