// Pruebas del servidor con una API simulada: node --test pruebas.js
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const path = require('path');
const { spawn } = require('child_process');

async function conServidor(api, revisar, puerto) {
  const falsa = http.createServer(api);
  await new Promise(ok => falsa.listen(0, '127.0.0.1', ok));
  const hijo = spawn(process.execPath, [path.join(__dirname, 'servidor.js')], {
    env: { ...process.env, API_URL: `http://127.0.0.1:${falsa.address().port}/t`, API_KEY: 'clave-de-prueba', PORT: puerto },
  });
  try {
    await new Promise((ok, mal) => { hijo.stdout.once('data', ok); hijo.once('exit', mal); });
    await revisar(`http://127.0.0.1:${puerto}`);
  } finally {
    hijo.kill();
    falsa.close();
  }
}

const json = (res, cuerpo, codigo = 200) => { res.writeHead(codigo); res.end(JSON.stringify(cuerpo)); };

test('recorre todas las páginas y envía la clave', () => conServidor((req, res) => {
  assert.strictEqual(req.headers.authorization, 'Bearer clave-de-prueba');
  const cursor = new URL(req.url, 'http://x').searchParams.get('cursor');
  json(res, cursor ? { data: [{ id: 'b' }], nextCursor: null } : { data: [{ id: 'a' }], nextCursor: '2' });
}, async base => {
  const r = await fetch(`${base}/api/tickets`);
  assert.deepStrictEqual(await r.json(), [{ id: 'a' }, { id: 'b' }]);
}, 3191));

for (const [nombre, api, mensaje, puerto] of [
  ['clave rechazada', (q, res) => json(res, {}, 401), /rechazó la clave/, 3192],
  ['error de la API', (q, res) => json(res, {}, 500), /código 500/, 3193],
  ['formato inesperado', (q, res) => res.end('<html>'), /formato inesperado/, 3194],
  ['página repetida', (q, res) => json(res, { data: [], nextCursor: 'x' }), /repitió/, 3195],
]) {
  test(nombre, () => conServidor(api, async base => {
    const r = await fetch(`${base}/api/tickets`);
    assert.strictEqual(r.status, 502);
    assert.match((await r.json()).error, mensaje);
  }, puerto));
}

test('entrega la página, sin la clave, y no expone el .env', () => conServidor((q, res) => res.end(), async base => {
  const pagina = await (await fetch(base)).text();
  assert.match(pagina, /<title>Tickets<\/title>/);
  assert.doesNotMatch(pagina, /API_KEY|clave-de-prueba/);
  assert.strictEqual((await fetch(`${base}/.env`)).status, 404);
  assert.strictEqual((await fetch(`${base}/api/no-existe`)).status, 404);
  const config = await (await fetch(`${base}/api/config`)).text();
  assert.match(config, /tickets/);
  assert.doesNotMatch(config, /clave-de-prueba/);
}, 3196));
