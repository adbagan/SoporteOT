// Consultas a la API, compartidas por el servidor local (servidor.js) y Netlify.
const ENDPOINTS = require('./endpoints');

module.exports = ({ API_URL, API_KEY }, dondeRevisar = 'el archivo .env') => {
  // Una sola consulta a la API, con la clave y los avisos de error.
  async function consultar(url) {
    let r;
    try {
      r = await fetch(url, {
        headers: { Authorization: `Bearer ${API_KEY}` },
        signal: AbortSignal.timeout(30000),
      });
    } catch {
      throw new Error('No hay conexión con la API o tardó demasiado');
    }
    if (r.status === 401 || r.status === 403) throw new Error(`La API rechazó la clave; revisa ${dondeRevisar}`);
    if (!r.ok) throw new Error(`La API respondió con el código ${r.status}`);
    return r.json().catch(() => { throw new Error('La API entregó un formato inesperado'); });
  }

  async function traer({ ruta, paginado }) {
    const base = ruta ? new URL(ruta, API_URL) : new URL(API_URL);
    if (!paginado) return consultar(base);
    const todos = [];
    const vistos = new Set();
    let cursor = null;
    do {
      const url = new URL(base);
      if (cursor) url.searchParams.set('cursor', cursor);
      const { data, nextCursor } = await consultar(url);
      if (!Array.isArray(data)) throw new Error('La API entregó un formato inesperado');
      todos.push(...data);
      if (nextCursor && vistos.has(nextCursor)) throw new Error('La API repitió una página');
      vistos.add(nextCursor);
      cursor = nextCursor;
    } while (cursor);
    return todos;
  }

  // Solo lectura y sin la clave completa.
  const config = () => ({
    url: API_URL,
    clave: `Configurada (termina en ${API_KEY.slice(-4)})`,
    endpoints: Object.entries(ENDPOINTS).map(([nombre, { ruta }]) =>
      ({ nombre, url: ruta ? new URL(ruta, API_URL).href : API_URL })),
  });

  return { ENDPOINTS, traer, config };
};
