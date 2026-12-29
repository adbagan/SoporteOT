// Toda la web en Netlify pasa por aquí. El sitio es público: no pide contraseña.
// La clave de la API queda en el servidor y nunca se envía al navegador.
import crearApi from '../../api.js';
import pagina from '../pagina.mjs';

const responder = (status, tipo, cuerpo, extra = {}) => new Response(cuerpo, {
  status,
  headers: { 'Content-Type': `${tipo}; charset=utf-8`, 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex, nofollow', ...extra },
});

export default async req => {
  const { API_URL, API_KEY } = process.env;
  if (!API_URL || !API_KEY) {
    return responder(503, 'text/plain', 'Faltan variables en el servidor: API_URL o API_KEY');
  }

  const ruta = new URL(req.url).pathname;
  if (ruta === '/') return responder(200, 'text/html', pagina);
  const { ENDPOINTS, traer, config } = crearApi({ API_URL, API_KEY }, 'las variables del servidor');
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
