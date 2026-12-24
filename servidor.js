// Servidor local: guarda la clave y entrega los tickets a la página.
const http = require('http');
const fs = require('fs');
const path = require('path');
const ENDPOINTS = require('./endpoints');

try {
  process.loadEnvFile(path.join(__dirname, '.env'));
} catch {
  console.error('No se encontró el archivo .env (se usan las variables del sistema).');
}
const { API_URL, API_KEY, PORT = 3100 } = process.env;
if (!API_URL || !API_KEY) {
  console.error('Falta API_URL o API_KEY en el archivo .env');
  process.exit(1);
}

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
  if (r.status === 401 || r.status === 403) throw new Error('La API rechazó la clave; revisa el archivo .env');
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

http.createServer(async (req, res) => {
  const enviar = (codigo, tipo, cuerpo) => {
    res.writeHead(codigo, { 'Content-Type': `${tipo}; charset=utf-8`, 'Cache-Control': 'no-store' });
    res.end(cuerpo);
  };
  if (req.url === '/') {
    return enviar(200, 'text/html', fs.readFileSync(path.join(__dirname, 'index.html')));
  }
  if (req.url === '/api/config') {
    // Solo lectura y sin la clave completa.
    return enviar(200, 'application/json', JSON.stringify({
      url: API_URL,
      clave: `Configurada (termina en ${API_KEY.slice(-4)})`,
      endpoints: Object.entries(ENDPOINTS).map(([nombre, { ruta }]) =>
        ({ nombre, url: ruta ? new URL(ruta, API_URL).href : API_URL })),
    }));
  }
  const nombre = req.url.startsWith('/api/') ? req.url.slice(5) : '';
  if (Object.hasOwn(ENDPOINTS, nombre)) {
    try {
      return enviar(200, 'application/json', JSON.stringify(await traer(ENDPOINTS[nombre])));
    } catch (e) {
      console.error(e.message);
      return enviar(502, 'application/json', JSON.stringify({ error: e.message }));
    }
  }
  enviar(404, 'text/plain', 'No encontrado');
}).listen(PORT, '127.0.0.1', () => console.log(`Abre http://localhost:${PORT}`));
