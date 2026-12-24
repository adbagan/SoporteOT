// Prueba de la versión Netlify: node --test netlify.test.js
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { execFileSync } = require('child_process');

test('sin contraseña no entrega nada; con ella, la página y los tickets', async () => {
  execFileSync(process.execPath, ['construir.js'], { cwd: __dirname });
  const falsa = http.createServer((q, res) => res.end(JSON.stringify({ data: [{ id: 'a' }], nextCursor: null })));
  await new Promise(ok => falsa.listen(0, '127.0.0.1', ok));
  const { default: app } = await import('./netlify/functions/app.mjs');
  const pedir = (ruta, clave) => app(new Request(`https://x.test${ruta}`, {
    headers: clave ? { authorization: `Basic ${Buffer.from(`u:${clave}`).toString('base64')}` } : {},
  }));
  try {
    Object.assign(process.env, { API_URL: `http://127.0.0.1:${falsa.address().port}/t`, API_KEY: 'clave-de-prueba' });
    delete process.env.APP_PASSWORD;
    assert.strictEqual((await pedir('/api/tickets')).status, 503);
    process.env.APP_PASSWORD = 'contraseña-de-prueba';
    for (const ruta of ['/', '/api/tickets', '/api/config', '/.env']) {
      assert.strictEqual((await pedir(ruta)).status, 401);
      assert.strictEqual((await pedir(ruta, 'otra')).status, 401);
    }
    assert.match(await (await pedir('/', 'contraseña-de-prueba')).text(), /<title>Tickets<\/title>/);
    assert.deepStrictEqual(await (await pedir('/api/tickets', 'contraseña-de-prueba')).json(), [{ id: 'a' }]);
    assert.strictEqual((await pedir('/.env', 'contraseña-de-prueba')).status, 404);
  } finally {
    falsa.close();
  }
});
