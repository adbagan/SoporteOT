// Prueba de la versión Vercel: node --test vercel.test.js
const test = require('node:test');
const assert = require('node:assert');
const { execFileSync } = require('child_process');

test('las rutas reescritas llegan a la página, la API y el 404', async () => {
  execFileSync(process.execPath, ['construir.js'], { cwd: __dirname });
  const { default: app } = await import('./api/app.mjs');
  Object.assign(process.env, { API_URL: 'http://127.0.0.1:9/t', API_KEY: 'clave-de-prueba' });
  const pedir = ruta => app.fetch(new Request(`https://x.test/api/app?ruta=${ruta}`));
  assert.match(await (await pedir('')).text(), /<title>Tickets<\/title>/);
  assert.strictEqual((await pedir('api/config')).status, 200);
  assert.strictEqual((await pedir('.env')).status, 404);
});
