// Prueba de la versión Vercel: node --test vercel.test.js
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { execFileSync } = require('child_process');

test('entrega la página y los tickets sin contraseña, sin mostrar la clave ni el .env', async () => {
  execFileSync(process.execPath, ['construir.js'], { cwd: __dirname });
  const falsa = http.createServer((q, res) => res.end(JSON.stringify({ data: [{ id: 'a' }], nextCursor: null })));
  await new Promise(ok => falsa.listen(0, '127.0.0.1', ok));
  const { default: app } = await import('./api/app.mjs');
  // Las rutas llegan como las reescribe vercel.json
  const pedir = ruta => app.fetch(new Request(`https://x.test/api/app?ruta=${ruta}`));
  try {
    delete process.env.API_KEY;
    assert.strictEqual((await pedir('api/tickets')).status, 503);
    Object.assign(process.env, { API_URL: `http://127.0.0.1:${falsa.address().port}/t`, API_KEY: 'clave-de-prueba' });
    const inicio = await (await pedir('')).text();
    assert.match(inicio, /<title>Tickets<\/title>/);
    assert.ok(!inicio.includes('clave-de-prueba'));
    assert.deepStrictEqual(await (await pedir('api/tickets')).json(), [{ id: 'a' }]);
    assert.ok(!(await (await pedir('api/config')).text()).includes('clave-de-prueba'));
    assert.strictEqual((await pedir('.env')).status, 404);
  } finally {
    falsa.close();
  }
});
