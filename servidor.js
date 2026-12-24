// Servidor local: guarda la clave y entrega los tickets a la página.
const http = require('http');
const fs = require('fs');
const path = require('path');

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

const { ENDPOINTS, traer, config } = require('./api')(process.env);

http.createServer(async (req, res) => {
  const enviar = (codigo, tipo, cuerpo) => {
    res.writeHead(codigo, { 'Content-Type': `${tipo}; charset=utf-8`, 'Cache-Control': 'no-store' });
    res.end(cuerpo);
  };
  if (req.url === '/') {
    return enviar(200, 'text/html', fs.readFileSync(path.join(__dirname, 'index.html')));
  }
  if (req.url === '/api/config') {
    return enviar(200, 'application/json', JSON.stringify(config()));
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
